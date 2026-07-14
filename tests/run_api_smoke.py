from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    port = int(os.environ.get("HAPA_TRELLIS_SMOKE_PORT", "8751"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        env = os.environ.copy()
        env["HAPA_TRELLIS_ROOT"] = str(root)
        env["HAPA_TRELLIS_PORT"] = str(port)
        env["HAPA_TRELLIS_ENGINE"] = "stub"
        env["HAPA_TRELLIS_DATA_DIR"] = str(tmp_path / "data")
        env["HAPA_TRELLIS_ARTIFACT_ROOT"] = str(tmp_path / "artifacts")
        env["HAPA_TRELLIS_TOKEN_PATH"] = str(tmp_path / ".node_token")
        image = tmp_path / "input.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n")
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "hapa_trellis_node.app:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=root,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.time() + 30
            while time.time() < deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
                        health = json.loads(response.read().decode("utf-8"))
                        assert health["ok"] is True
                        assert health["service"] == "hapa-trellis"
                        assert health["node"] == ".hapaTrellis"
                        break
                except Exception:
                    time.sleep(0.5)
            else:
                raise RuntimeError("server did not start")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/local/session", timeout=10) as response:
                session = json.loads(response.read().decode("utf-8"))
            assert session["node"] == ".hapaTrellis"
            token = session["token"]
            assert token == (tmp_path / ".node_token").read_text(encoding="utf-8").strip()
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
                    print(json.dumps(payload, indent=2, sort_keys=True))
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


if __name__ == "__main__":
    main()
