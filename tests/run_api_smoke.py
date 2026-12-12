from __future__ import annotations

import json
import os
import socket
import urllib.error
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    if os.environ.get("TRELLIS_SMOKE_CHILD"):
        raise RuntimeError("smoke test recursion")
    port = int(os.environ.get("HAPA_TRELLIS_SMOKE_PORT", "0"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "TRELLIS_SMOKE_CHILD": "1",
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(root / "python"),
               "HAPA_TRELLIS_ENGINE_DIR": str(tmp_path / "no-engine")}
        listener = socket.socket()
        listener.bind(("127.0.0.1", port))
        port = listener.getsockname()[1]
        env["HAPA_TRELLIS_ROOT"] = str(root)
        env["HAPA_TRELLIS_PORT"] = str(port)
        env["HAPA_TRELLIS_ENGINE"] = "stub"
        env["HAPA_TRELLIS_DATA_DIR"] = str(tmp_path / "data")
        env["HAPA_TRELLIS_ARTIFACT_ROOT"] = str(tmp_path / "artifacts")
        env["HAPA_TRELLIS_TOKEN_PATH"] = str(tmp_path / ".node_token")
        image = tmp_path / "input.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n")
        proc = subprocess.Popen(
            [sys.executable, "-B", str(root / "tests/serve_fixture.py"), str(listener.fileno())],
            pass_fds=(listener.fileno(),),
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            listener.close()
            deadline = time.time() + 30
            while time.time() < deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
                        health = json.loads(response.read().decode("utf-8"))
                        assert health["runtime"]["pid"] == proc.pid
                        assert health["ok"] is True
                        assert health["service"] == "hapa-trellis"
                        assert health["node"] == ".hapaTrellis"
                        break
                except Exception:
                    time.sleep(0.5)
            else:
                raise RuntimeError("server did not start")
            token = (tmp_path / ".node_token").read_text(encoding="utf-8").strip()
            base = f"http://127.0.0.1:{port}"
            headers = {"Origin": base, "X-Hapa-Intent": "trellis-dashboard", "Sec-Fetch-Site": "same-origin"}

            def fetch(path, method="GET", body=None, extra=None, expected=200):
                request = urllib.request.Request(base + path, method=method, data=body, headers=extra or {})
                try:
                    response = urllib.request.urlopen(request, timeout=4)
                except urllib.error.HTTPError as exc:
                    response = exc
                with response:
                    assert response.code == expected, (path, response.code, expected)
                    content = response.read()
                    assert token.encode() not in content
                    if expected != 200:
                        assert "set-cookie" not in response.headers
                    return content, response.headers

            for path in ("/", "/app.js", "/session.js", "/health"):
                fetch(path)
            fetch("/local/session", expected=405)
            fetch("/local/session", "POST", b"{}", headers, 400)
            fetch("/local/session", "POST", b"", {**headers, "Origin": "http://localhost"}, 403)
            content, response = fetch("/local/session", "POST", b"", headers)
            assert json.loads(content) == {"ok": True, "node": ".hapaTrellis"}
            cookie = response["Set-Cookie"]
            assert all(k in cookie.lower() for k in ("httponly", "samesite=strict", "max-age="))
            browser = {**headers, "Cookie": cookie.split(";")[0]}
            fetch("/capabilities", expected=401)
            fetch("/capabilities", extra=browser)
            fetch("/v1/docs/overview", extra=browser)
            fetch("/v1/docs/unknown", extra=browser, expected=404)
            fetch("/v1/tasks", extra={"Cookie": browser["Cookie"]}, expected=403)
            capabilities_request = urllib.request.Request(
                f"http://127.0.0.1:{port}/capabilities",
                headers={"Authorization": f"Bearer {token}"},
                method="GET",
            )
            with urllib.request.urlopen(capabilities_request, timeout=10) as response:
                capabilities = json.loads(response.read().decode("utf-8"))
            assert capabilities["hapa_protocol"]["ui_cli_api_parity"] is True
            assert capabilities["api"]["local_session"] == "/local/session"
            command = {
                "api_version": "v1",
                "command_id": "smoke-command",
                "actor": "smoke",
                "kind": "generate.3d_asset",
                "mode": "forge",
                "payload": {"image_path": str(image), "output_format": "glb"},
                "provenance": {"surface": "api-smoke"},
                "options": {},
            }
            fetch("/v1/commands", "POST", json.dumps(command).encode(), {
                **browser, "Content-Type": "application/json", "Origin": "http://localhost"}, 403)
            denied, _ = fetch("/v1/commands", "POST", json.dumps(command).encode(), {
                **headers, "Content-Type": "application/json"}, 401)
            assert json.loads(denied)["detail"]["phase"] == "pre_dispatch"
            assert json.loads(fetch("/v1/tasks", extra=browser)[0])["tasks"] == []
            request = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/commands",
                data=json.dumps(command).encode("utf-8"),
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                task_id = json.loads(response.read().decode("utf-8"))["task"]["task_id"]
            deadline = time.time() + 60
            while time.time() < deadline:
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/tasks/{task_id}",
                    headers={"Authorization": f"Bearer {token}"},
                    method="GET",
                )
                with urllib.request.urlopen(request, timeout=10) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                status = payload["task"]["status"]
                if status == "succeeded":
                    telemetry_request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/v1/telemetry",
                        headers={"Authorization": f"Bearer {token}"},
                        method="GET",
                    )
                    with urllib.request.urlopen(telemetry_request, timeout=10) as response:
                        telemetry = json.loads(response.read().decode("utf-8"))
                    assert telemetry["node"] == ".hapaTrellis"
                    assert telemetry["metrics"]["succeeded"] >= 1
                    print(json.dumps({"ok": True, "stub": status, "session": "verified", "telemetry": True}))
                    return
                if status == "failed":
                    raise RuntimeError(payload["task"].get("error"))
                time.sleep(1)
            raise RuntimeError(f"task timed out: {task_id}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


if __name__ == "__main__":
    main()
