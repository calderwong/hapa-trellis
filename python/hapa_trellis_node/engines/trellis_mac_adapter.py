from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional


class TrellisMacAdapter:
    name = "trellis-mac"

    def __init__(self, engine_dir: Optional[Path], engine_python: Optional[Path] = None):
        if engine_dir is None:
            raise ValueError("HAPA_TRELLIS_ENGINE_DIR is required for trellis-mac")
        self.engine_dir = engine_dir
        self.generate_py = self.engine_dir / "generate.py"
        if not self.generate_py.exists():
            raise FileNotFoundError(f"generate.py not found in {self.engine_dir}")
        self.engine_python = engine_python or self.engine_dir / ".venv" / "bin" / "python"
        if not self.engine_python.exists():
            raise FileNotFoundError(
                f"trellis-mac Python environment not found: {self.engine_python}. "
                f"Run setup first: cd {self.engine_dir} && bash setup.sh"
            )

    def generate(self, payload: dict, output_dir: Path) -> Path:
        output_format = payload.get("output_format", "glb")
        output_dir.mkdir(parents=True, exist_ok=True)
        output_stem = output_dir / "asset"
        cmd = [
            str(self.engine_python),
            str(self.generate_py),
            str(Path(payload["image_path"]).expanduser().resolve()),
            "--seed",
            str(payload.get("seed") or 0),
            "--output",
            str(output_stem),
            "--pipeline-type",
            str(payload.get("pipeline_type", "512")),
            "--texture-size",
            str(payload.get("texture_size", 1024)),
        ]
        if payload.get("no_texture"):
            cmd.append("--no-texture")
        env = dict(os.environ)
        env["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"
        result = subprocess.run(cmd, cwd=self.engine_dir, env=env, text=True, capture_output=True)
        (output_dir / "trellis_mac_stdout.log").write_text(result.stdout or "", encoding="utf-8")
        (output_dir / "trellis_mac_stderr.log").write_text(result.stderr or "", encoding="utf-8")
        if result.returncode != 0:
            raise RuntimeError(
                f"trellis-mac failed with exit code {result.returncode}. "
                f"See {output_dir / 'trellis_mac_stderr.log'}"
            )
        candidates = [output_stem.with_suffix(f".{output_format}"), output_dir / f"asset.{output_format}"]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        found = sorted(output_dir.glob(f"*.{output_format}"))
        if found:
            return found[0]
        raise FileNotFoundError(f"trellis-mac did not produce a .{output_format} asset in {output_dir}")
