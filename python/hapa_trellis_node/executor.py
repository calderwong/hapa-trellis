from __future__ import annotations

from pathlib import Path
from typing import Optional

from pydantic import ValidationError

from .asset_validation import validate_asset
from .card_mint import mint_model_card
from .config import Settings
from .engines.stub_adapter import StubTrellisAdapter
from .engines.trellis_mac_adapter import TrellisMacAdapter
from .models import GeneratePayload, TaskRecord
from .persistence import TrellisStore


def _select_adapter(settings: Settings, engine: Optional[str]):
    selected = engine or settings.engine
    if selected == "stub":
        return StubTrellisAdapter()
    if selected == "trellis-mac":
        return TrellisMacAdapter(settings.trellis_engine_dir, settings.trellis_engine_python)
    raise ValueError(f"unsupported engine: {selected}")


class TrellisExecutor:
    def __init__(self, settings: Settings, store: TrellisStore):
        self.settings = settings
        self.store = store

    def execute(self, task: TaskRecord) -> TaskRecord:
        command = task.request
        if command.get("kind") != "generate.3d_asset":
            raise ValueError(f"unsupported queued command: {command.get('kind')}")
        try:
            self.store.update_task(task.task_id, stage="input.validating", progress=0.05)
            payload_model = GeneratePayload.model_validate(command.get("payload", {}))
            payload = payload_model.model_dump()
            image_path = Path(payload["image_path"]).expanduser().resolve()
            if not image_path.exists() or not image_path.is_file():
                raise FileNotFoundError(f"image_path does not exist or is not a file: {image_path}")
            payload["image_path"] = str(image_path)
            engine_name = payload.get("engine") or self.settings.engine
            payload["engine"] = engine_name
            command["payload"] = payload

            run_dir = self.settings.artifact_root / "runs" / task.task_id
            output_dir = run_dir / "output"
            run_dir.mkdir(parents=True, exist_ok=True)
            self.store.update_task(task.task_id, stage="input.staging", progress=0.12)

            adapter = _select_adapter(self.settings, engine_name)
            self.store.update_task(task.task_id, stage="engine.loading", progress=0.18)
            self.store.log_event("engine.selected", {"engine": adapter.name}, task.task_id)

            self.store.update_task(task.task_id, stage="trellis.generating", progress=0.35)
            asset_path = adapter.generate(payload, output_dir)

            self.store.update_task(task.task_id, stage="asset.validating", progress=0.82)
            validation = validate_asset(asset_path, payload["output_format"])
            asset = self.store.create_asset(
                task_id=task.task_id,
                kind="model3d",
                path=str(asset_path),
                format=payload["output_format"],
                sha256=str(validation["sha256"]),
                bytes_count=int(validation["bytes"]),
                metadata={"engine": adapter.name, "quality": payload["quality"]},
            )

            result: dict[str, object] = {
                "asset_id": asset.asset_id,
                "asset_path": asset.path,
                "asset_format": asset.format,
                "asset_sha256": asset.sha256,
            }
            if payload.get("mint_card", True):
                self.store.update_task(task.task_id, stage="card.minting", progress=0.92)
                card = mint_model_card(task.task_id, command, asset, run_dir)
                result["card_id"] = card["card_id"]
                result["card_path"] = card["card_path"]
                result["card_sha256"] = card["card_sha256"]
            self.store.update_task(
                task.task_id,
                status="succeeded",
                stage="complete",
                progress=1.0,
                result=result,
                completed=True,
            )
            self.store.log_event("task.succeeded", result, task.task_id)
        except (Exception, ValidationError) as exc:
            self.store.update_task(
                task.task_id,
                status="failed",
                stage="failed",
                progress=1.0,
                error=str(exc),
                completed=True,
            )
            self.store.log_event("task.failed", {"error": str(exc)}, task.task_id)
        return self.store.get_task(task.task_id)
