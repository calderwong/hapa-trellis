from __future__ import annotations

from pathlib import Path

from .asset_validation import sha256_file


def image_provenance(image_path: str) -> dict[str, object]:
    path = Path(image_path).expanduser().resolve()
    payload: dict[str, object] = {"image_path": str(path), "exists": path.exists()}
    if path.exists() and path.is_file():
        payload["image_sha256"] = sha256_file(path)
        payload["image_bytes"] = path.stat().st_size
    return payload
