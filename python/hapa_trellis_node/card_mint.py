from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

from .asset_validation import sha256_file
from .models import AssetRecord, utc_now
from .provenance import image_provenance


def mint_model_card(task_id: str, command: dict, asset: AssetRecord, run_dir: Path) -> dict[str, object]:
    payload = command.get("payload", {})
    card_id = f"trellis-card-{uuid4()}"
    card = {
        "type": "card",
        "api_version": "v1",
        "id": card_id,
        "kind": "model3d",
        "mediaKind": "model3d",
        "title": "Hapa Trellis 3D Asset",
        "createdAt": utc_now(),
        "asset": {
            "asset_id": asset.asset_id,
            "localPath": asset.path,
            "format": asset.format,
            "sha256": asset.sha256,
            "bytes": asset.bytes,
        },
        "source": image_provenance(str(payload.get("image_path", ""))),
        "hapa": {
            "node": ".hapaTrellis",
            "task_id": task_id,
            "command_id": command.get("command_id"),
            "engine": payload.get("engine") or command.get("options", {}).get("engine") or "stub",
        },
        "provenance": {
            "surface": command.get("provenance", {}).get("surface", "unknown"),
            "actor": command.get("actor"),
            "parameters": payload,
        },
        "tags": ["hapa", "trellis", "model3d", "generated"],
    }
    card_path = run_dir / "card.json"
    card_path.write_text(json.dumps(card, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"card_id": card_id, "card_path": str(card_path), "card_sha256": sha256_file(card_path), "card": card}
