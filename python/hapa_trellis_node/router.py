from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import Settings
from .engine_status import assess_trellis_engine
from .models import CommandEnvelope
from .persistence import TrellisStore


class TrellisRouter:
    def __init__(self, settings: Settings, store: TrellisStore):
        self.settings = settings
        self.store = store

    def capabilities(self) -> dict[str, Any]:
        engine_status = assess_trellis_engine(self.settings.trellis_engine_dir, self.settings.trellis_engine_python)
        return {
            "node": ".hapaTrellis",
            "api_version": "v1",
            "engines": ["stub", "trellis-mac"],
            "active_engine": self.settings.engine,
            "output_formats": ["glb", "obj"],
            "qualities": ["draft", "standard", "high"],
            "pipeline_types": ["512", "1024", "1024_cascade"],
            "texture_sizes": [512, 1024, 2048],
            "commands": [
                "generate.3d_asset",
                "capabilities.get",
                "tasks.get",
                "tasks.list",
                "assets.get",
                "assets.list",
            ],
            "hapa_protocol": {
                "command_envelope": "v1",
                "ui_cli_api_parity": True,
                "loopback_bearer_auth": True,
                "queue_first": True,
                "card_provenance": True,
                "telemetry": True,
            },
            "api": {
                "health": "/health",
                "local_session": "/local/session",
                "session_method": "POST",
                "docs": "/v1/docs/{name}",
                "commands": "/v1/commands",
                "tasks": "/v1/tasks",
                "assets": "/v1/assets",
                "events": "/v1/events",
                "telemetry": "/v1/telemetry",
                "engine_status": "/v1/engine/status",
            },
            "artifact_root": str(self.settings.artifact_root),
            "trellis_engine_dir": str(self.settings.trellis_engine_dir) if self.settings.trellis_engine_dir else None,
            "trellis_engine_status": engine_status,
        }

    def dispatch(self, envelope: CommandEnvelope) -> dict[str, Any]:
        command = envelope.model_dump()
        self.store.log_event("command.received", {"kind": envelope.kind, "command_id": envelope.command_id})
        if envelope.kind == "capabilities.get":
            return {"ok": True, "capabilities": self.capabilities()}
        if envelope.kind == "generate.3d_asset":
            task = self.store.create_task(command)
            return {"ok": True, "queued": True, "task": task.model_dump()}
        if envelope.kind == "tasks.get":
            task_id = str(envelope.payload.get("task_id", ""))
            return {"ok": True, "task": self.store.get_task(task_id).model_dump()}
        if envelope.kind == "tasks.list":
            limit = int(envelope.payload.get("limit", 50))
            return {"ok": True, "tasks": [task.model_dump() for task in self.store.list_tasks(limit)]}
        if envelope.kind == "assets.get":
            asset_id = str(envelope.payload.get("asset_id", ""))
            return {"ok": True, "asset": self.store.get_asset(asset_id).model_dump()}
        if envelope.kind == "assets.list":
            limit = int(envelope.payload.get("limit", 50))
            return {"ok": True, "assets": [asset.model_dump() for asset in self.store.list_assets(limit)]}
        raise ValueError(f"unsupported command kind: {envelope.kind}")

    def asset_download_path(self, asset_id: str) -> Path:
        asset = self.store.get_asset(asset_id)
        path = Path(asset.path).expanduser().resolve()
        artifact_root = self.settings.artifact_root.resolve()
        if artifact_root not in path.parents and path != artifact_root:
            raise PermissionError("asset path is outside artifact root")
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(str(path))
        return path
