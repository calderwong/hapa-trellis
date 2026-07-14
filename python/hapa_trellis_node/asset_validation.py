from __future__ import annotations

import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_asset(path: Path, expected_format: str) -> dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(str(path))
    if not path.is_file():
        raise ValueError(f"asset path is not a file: {path}")
    if path.suffix.lower().lstrip(".") != expected_format.lower():
        raise ValueError(f"expected .{expected_format} asset, got {path.name}")
    size = path.stat().st_size
    if size <= 0:
        raise ValueError(f"asset is empty: {path}")
    return {"sha256": sha256_file(path), "bytes": size}
