from __future__ import annotations

import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Optional


def discover_trellis_engine_dir(project_root: Path) -> Optional[Path]:
    candidates = [
        project_root / "upstream" / "trellis-mac",
        project_root.parent / "hapa-trellis-mac-3d-generation" / "upstream" / "trellis-mac",
        project_root.parent
        / "Project Cymatica_Vision"
        / "cymatica"
        / "hapa-trellis-mac-3d-generation"
        / "upstream"
        / "trellis-mac",
    ]
    for candidate in candidates:
        if (candidate / "generate.py").exists():
            return candidate.resolve()
    return None


def assess_trellis_engine(engine_dir: Optional[Path], engine_python: Optional[Path] = None) -> dict[str, object]:
    path = engine_dir.expanduser().resolve() if engine_dir else None
    venv_python = path / ".venv" / "bin" / "python" if path else None
    selected_python = engine_python.expanduser().resolve() if engine_python else venv_python
    generate_py = path / "generate.py" if path else None
    setup_sh = path / "setup.sh" if path else None
    pyproject = path / "pyproject.toml" if path else None
    trellis_checkout = path / "TRELLIS.2" if path else None
    deps_dir = path / "deps" if path else None

    missing: list[str] = []
    if not path:
        missing.append("engine_dir")
    elif not path.exists():
        missing.append("engine_dir_exists")
    if not generate_py or not generate_py.exists():
        missing.append("generate.py")
    if not selected_python or not selected_python.exists():
        missing.append("engine_python")
    if not trellis_checkout or not trellis_checkout.exists():
        missing.append("TRELLIS.2 checkout")

    ready = not missing
    setup_command = None
    if path and setup_sh and setup_sh.exists():
        setup_command = f"cd {path} && bash setup.sh"

    return {
        "found": bool(path and path.exists()),
        "ready": ready,
        "engine_dir": str(path) if path else None,
        "generate_py": str(generate_py) if generate_py else None,
        "generate_py_exists": bool(generate_py and generate_py.exists()),
        "setup_sh": str(setup_sh) if setup_sh else None,
        "setup_sh_exists": bool(setup_sh and setup_sh.exists()),
        "pyproject": str(pyproject) if pyproject else None,
        "pyproject_exists": bool(pyproject and pyproject.exists()),
        "venv_python": str(venv_python) if venv_python else None,
        "venv_python_exists": bool(venv_python and venv_python.exists()),
        "engine_python": str(selected_python) if selected_python else None,
        "engine_python_exists": bool(selected_python and selected_python.exists()),
        "trellis2_checkout": str(trellis_checkout) if trellis_checkout else None,
        "trellis2_checkout_exists": bool(trellis_checkout and trellis_checkout.exists()),
        "deps_dir": str(deps_dir) if deps_dir else None,
        "deps_dir_exists": bool(deps_dir and deps_dir.exists()),
        "missing": missing,
        "setup_command": setup_command,
        "python_version": sys.version,
        "machine": platform.machine(),
        "macos": platform.mac_ver()[0],
        "hf_cli": shutil.which("hf"),
        "xcodebuild": shutil.which("xcodebuild"),
        "env": {
            "HAPA_TRELLIS_ENGINE": os.environ.get("HAPA_TRELLIS_ENGINE"),
            "HAPA_TRELLIS_ENGINE_DIR": os.environ.get("HAPA_TRELLIS_ENGINE_DIR"),
            "HAPA_TRELLIS_ENGINE_PYTHON": os.environ.get("HAPA_TRELLIS_ENGINE_PYTHON"),
        },
    }
