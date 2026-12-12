from __future__ import annotations

import argparse
import json
import os
import sys
import socket
import time
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4

import uvicorn

from .config import load_settings
from .engine_status import assess_trellis_engine


def _settings():
    return load_settings()


def _base_url(args: argparse.Namespace) -> str:
    if args.base_url:
        return args.base_url.rstrip("/")
    settings = _settings()
    return settings.base_url


def _token(args: argparse.Namespace) -> str:
    if args.token:
        return args.token
    settings = _settings()
    return settings.token


def _request(args: argparse.Namespace, method: str, path: str, body: dict | None = None) -> dict:
    data = None
    headers = {"Authorization": f"Bearer {_token(args)}"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(_base_url(args) + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {detail}") from exc


def _print_json(payload: dict) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _envelope(kind: str, payload: dict, actor: str = "cli:hapa-trellis", mode: str = "forge") -> dict:
    return {
        "api_version": "v1",
        "command_id": str(uuid4()),
        "actor": actor,
        "kind": kind,
        "mode": mode,
        "payload": payload,
        "provenance": {"surface": "cli"},
        "options": {},
    }


def cmd_serve(args: argparse.Namespace) -> None:
    host = args.host if args.host is not None else os.environ.get("HAPA_TRELLIS_HOST", "127.0.0.1")
    port = args.port if args.port is not None else int(os.environ.get("HAPA_TRELLIS_PORT", "8750"))
    if host not in {"127.0.0.1", "::1"} or not 1 <= port <= 65535:
        _print_json({"ok": False, "error": "A literal loopback address and valid port are required"})
        raise SystemExit(2)
    family = socket.AF_INET6 if host == "::1" else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((host, port))
        run_listener(listener)


def run_listener(listener: socket.socket) -> None:
    """Attest the actual socket. A wildcard can look local in an ASGI request."""
    from .app import app

    host, port = listener.getsockname()[:2]
    if host not in {"127.0.0.1", "::1"} or not port:
        raise ValueError("Expected a bound loopback socket")
    os.environ.update(HAPA_TRELLIS_HOST=host, HAPA_TRELLIS_PORT=str(port))
    app.state.listener = (host, port)
    try:
        uvicorn.run(app, fd=listener.fileno(), reload=False, proxy_headers=False,
                    workers=1, access_log=False)
    finally:
        app.state.listener = None


def cmd_health(args: argparse.Namespace) -> None:
    with urllib.request.urlopen(_base_url(args) + "/health", timeout=args.timeout) as response:
        _print_json(json.loads(response.read().decode("utf-8")))


def cmd_capabilities(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", "/capabilities"))


def cmd_generate(args: argparse.Namespace) -> None:
    payload = {
        "image_path": args.image_path,
        "output_format": args.output_format,
        "quality": args.quality,
        "queue": True,
        "mint_card": not args.no_mint_card,
        "pipeline_type": args.pipeline_type,
        "texture_size": args.texture_size,
        "seed": args.seed,
        "no_texture": args.no_texture,
    }
    if args.engine:
        payload["engine"] = args.engine
    response = _request(args, "POST", "/v1/commands", _envelope("generate.3d_asset", payload))
    if args.wait and response.get("task"):
        task_id = response["task"]["task_id"]
        deadline = time.time() + args.wait_timeout
        while time.time() < deadline:
            latest = _request(args, "GET", f"/v1/tasks/{task_id}")
            status = latest["task"]["status"]
            if status in {"succeeded", "failed"}:
                _print_json(latest)
                return
            time.sleep(args.poll_interval)
        raise SystemExit(f"timed out waiting for task {task_id}")
    _print_json(response)


def cmd_tasks(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", f"/v1/tasks?limit={args.limit}"))


def cmd_task_get(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", f"/v1/tasks/{args.task_id}"))


def cmd_assets(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", f"/v1/assets?limit={args.limit}"))


def cmd_asset_download(args: argparse.Namespace) -> None:
    request = urllib.request.Request(
        _base_url(args) + f"/v1/assets/{args.asset_id}/download",
        headers={"Authorization": f"Bearer {_token(args)}"},
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=args.timeout) as response:
        data = response.read()
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    _print_json({"ok": True, "output": str(output), "bytes": len(data)})


def cmd_doctor(args: argparse.Namespace) -> None:
    settings = _settings()
    trellis_status = assess_trellis_engine(settings.trellis_engine_dir, settings.trellis_engine_python)
    payload = {
        "ok": True,
        "python": sys.version,
        "project_root": str(settings.project_root),
        "db_path": str(settings.db_path),
        "artifact_root": str(settings.artifact_root),
        "token_path": str(settings.token_path),
        "engine": settings.engine,
        "trellis_engine_dir": str(settings.trellis_engine_dir) if settings.trellis_engine_dir else None,
        "trellis_engine_status": trellis_status,
    }
    if settings.engine == "trellis-mac":
        payload["ok"] = bool(trellis_status.get("ready"))
    _print_json(payload)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hapa-trellis")
    parser.add_argument("--base-url")
    parser.add_argument("--token")
    parser.add_argument("--timeout", type=float, default=30.0)
    sub = parser.add_subparsers(required=True)

    serve = sub.add_parser("serve")
    serve.add_argument("--host")
    serve.add_argument("--port", type=int)
    serve.set_defaults(func=cmd_serve)

    health = sub.add_parser("health")
    health.set_defaults(func=cmd_health)

    capabilities = sub.add_parser("capabilities")
    capabilities.set_defaults(func=cmd_capabilities)

    generate = sub.add_parser("generate")
    generate.add_argument("--image-path", required=True)
    generate.add_argument("--output-format", choices=["glb", "obj"], default="glb")
    generate.add_argument("--quality", choices=["draft", "standard", "high"], default="standard")
    generate.add_argument("--pipeline-type", choices=["512", "1024", "1024_cascade"], default="512")
    generate.add_argument("--texture-size", type=int, choices=[512, 1024, 2048], default=1024)
    generate.add_argument("--seed", type=int)
    generate.add_argument("--engine", choices=["stub", "trellis-mac"])
    generate.add_argument("--no-texture", action="store_true")
    generate.add_argument("--no-mint-card", action="store_true")
    generate.add_argument("--wait", action="store_true")
    generate.add_argument("--wait-timeout", type=float, default=120.0)
    generate.add_argument("--poll-interval", type=float, default=1.0)
    generate.set_defaults(func=cmd_generate)

    tasks = sub.add_parser("tasks")
    tasks.add_argument("--limit", type=int, default=50)
    tasks.set_defaults(func=cmd_tasks)

    task_get = sub.add_parser("task-get")
    task_get.add_argument("--task-id", required=True)
    task_get.set_defaults(func=cmd_task_get)

    assets = sub.add_parser("assets")
    assets.add_argument("--limit", type=int, default=50)
    assets.set_defaults(func=cmd_assets)

    download = sub.add_parser("asset-download")
    download.add_argument("--asset-id", required=True)
    download.add_argument("--output", required=True)
    download.set_defaults(func=cmd_asset_download)

    doctor = sub.add_parser("doctor")
    doctor.set_defaults(func=cmd_doctor)
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
