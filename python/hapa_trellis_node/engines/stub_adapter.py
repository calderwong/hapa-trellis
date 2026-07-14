from __future__ import annotations

import json
from pathlib import Path


def _write_stub_glb(path: Path) -> None:
    document = {
        "asset": {"version": "2.0", "generator": "hapa-trellis-stub"},
        "scene": 0,
        "scenes": [{"nodes": []}],
        "nodes": [],
    }
    json_bytes = json.dumps(document, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4:
        json_bytes += b" "
    total_length = 12 + 8 + len(json_bytes)
    with path.open("wb") as handle:
        handle.write(b"glTF")
        handle.write((2).to_bytes(4, "little"))
        handle.write(total_length.to_bytes(4, "little"))
        handle.write(len(json_bytes).to_bytes(4, "little"))
        handle.write(b"JSON")
        handle.write(json_bytes)


def _write_stub_obj(path: Path) -> None:
    path.write_text(
        "o hapa_trellis_stub\n"
        "v -0.5 0.0 -0.5\n"
        "v 0.5 0.0 -0.5\n"
        "v 0.0 0.0 0.5\n"
        "v 0.0 0.75 0.0\n"
        "f 1 2 4\n"
        "f 2 3 4\n"
        "f 3 1 4\n"
        "f 1 3 2\n",
        encoding="utf-8",
    )


class StubTrellisAdapter:
    name = "stub"

    def generate(self, payload: dict, output_dir: Path) -> Path:
        output_format = payload.get("output_format", "glb")
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"asset.{output_format}"
        if output_format == "glb":
            _write_stub_glb(path)
        elif output_format == "obj":
            _write_stub_obj(path)
        else:
            raise ValueError(f"unsupported output_format: {output_format}")
        manifest = {
            "engine": self.name,
            "output": str(path),
            "source_image": payload.get("image_path"),
            "quality": payload.get("quality"),
            "pipeline_type": payload.get("pipeline_type"),
            "texture_size": payload.get("texture_size"),
        }
        (output_dir / "engine_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        return path
