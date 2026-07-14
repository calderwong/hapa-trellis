#!/usr/bin/env bash
set -eo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENGINE_DIR="${HAPA_TRELLIS_ENGINE_DIR:-/Users/calderwong/Desktop/Project Cymatica_Vision/cymatica/hapa-trellis-mac-3d-generation/upstream/trellis-mac}"
ENGINE_PYTHON="${HAPA_TRELLIS_ENGINE_PYTHON:-$ENGINE_DIR/.venv/bin/python}"

if [[ ! -x "$ENGINE_PYTHON" ]]; then
  echo "Missing Trellis engine Python: $ENGINE_PYTHON" >&2
  exit 1
fi

"$ENGINE_PYTHON" - <<'PY'
from huggingface_hub import get_token, hf_hub_download

checks = [
    ('microsoft/TRELLIS.2-4B', 'pipeline.json'),
    ('facebook/dinov3-vitl16-pretrain-lvd1689m', 'config.json'),
    ('briaai/RMBG-2.0', 'config.json'),
]
failed = []
for repo, filename in checks:
    try:
        path = hf_hub_download(repo_id=repo, filename=filename, token=get_token(), local_files_only=False)
        print(f'OK {repo}/{filename}: {path}')
    except Exception as exc:
        failed.append((repo, filename, type(exc).__name__, str(exc)))
        print(f'BLOCKED {repo}/{filename}: {type(exc).__name__}: {exc}')

if failed:
    print('\nRequired approvals:')
    for repo, _, _, _ in failed:
        print(f'  https://huggingface.co/{repo}')
    raise SystemExit(1)
PY
