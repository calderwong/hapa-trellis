from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .engine_status import discover_trellis_engine_dir


@dataclass(frozen=True)
class Settings:
    project_root: Path
    data_dir: Path
    db_path: Path
    artifact_root: Path
    runtime_path: Path
    token_path: Path
    host: str
    port: int
    token: str
    engine: str
    trellis_engine_dir: Optional[Path]
    trellis_engine_python: Optional[Path]
    worker_poll_seconds: float

    @property
    def base_url(self) -> str:
        host = "[::1]" if self.host == "::1" else self.host
        return f"http://{host}:{self.port}"


def _root() -> Path:
    raw = os.environ.get("HAPA_TRELLIS_ROOT")
    if raw:
        return Path(raw).expanduser().resolve()
    return Path.cwd().resolve()


def _read_or_create_token(path: Path) -> str:
    env_token = os.environ.get("HAPA_TRELLIS_TOKEN")
    if env_token:
        return env_token.strip()
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    token = secrets.token_hex(32)
    path.write_text(token + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return token


def load_settings() -> Settings:
    project_root = _root()
    data_dir = Path(os.environ.get("HAPA_TRELLIS_DATA_DIR", project_root / "data")).expanduser().resolve()
    artifact_root = Path(
        os.environ.get("HAPA_TRELLIS_ARTIFACT_ROOT", Path.home() / "hapa_artifacts" / "hapa-trellis")
    ).expanduser().resolve()
    token_path = Path(os.environ.get("HAPA_TRELLIS_TOKEN_PATH", project_root / ".node_token")).expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    artifact_root.mkdir(parents=True, exist_ok=True)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    engine_dir_raw = os.environ.get("HAPA_TRELLIS_ENGINE_DIR")
    discovered_engine_dir = discover_trellis_engine_dir(project_root)
    trellis_engine_dir = Path(engine_dir_raw).expanduser().resolve() if engine_dir_raw else discovered_engine_dir
    engine_python_raw = os.environ.get("HAPA_TRELLIS_ENGINE_PYTHON")
    trellis_engine_python = Path(engine_python_raw).expanduser().resolve() if engine_python_raw else None
    return Settings(
        project_root=project_root,
        data_dir=data_dir,
        db_path=data_dir / "hapa_trellis.db",
        artifact_root=artifact_root,
        runtime_path=data_dir / "runtime.json",
        token_path=token_path,
        host=os.environ.get("HAPA_TRELLIS_HOST", "127.0.0.1"),
        port=int(os.environ.get("HAPA_TRELLIS_PORT", "8750")),
        token=_read_or_create_token(token_path),
        engine=os.environ.get("HAPA_TRELLIS_ENGINE", "stub"),
        trellis_engine_dir=trellis_engine_dir,
        trellis_engine_python=trellis_engine_python,
        worker_poll_seconds=float(os.environ.get("HAPA_TRELLIS_WORKER_POLL_SECONDS", "0.5")),
    )


def write_runtime(settings: Settings) -> None:
    runtime = {
        "service": "hapa-trellis",
        "base_url": settings.base_url,
        "token_path": str(settings.token_path),
        "db_path": str(settings.db_path),
        "artifact_root": str(settings.artifact_root),
        "engine": settings.engine,
        "trellis_engine_dir": str(settings.trellis_engine_dir) if settings.trellis_engine_dir else None,
        "trellis_engine_python": str(settings.trellis_engine_python) if settings.trellis_engine_python else None,
    }
    settings.runtime_path.write_text(json.dumps(runtime, indent=2) + "\n", encoding="utf-8")
