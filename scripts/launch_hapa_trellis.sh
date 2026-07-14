#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3.11}"
VENV="$ROOT/.venv"

usage() {
  cat <<'USAGE'
Usage: scripts/launch_hapa_trellis.sh [--doctor|--setup|--run|--electron|--desktop|--open|--test]

  --doctor    Print environment details
  --setup     Create venv and install the node package
  --run       Start the local hapa-trellis server
  --electron  Start the Electron desktop shell
  --desktop   Alias for --electron
  --open      Open the local web dashboard in the default browser
  --test      Run baseline tests
USAGE
}

ensure_venv() {
  if [[ ! -x "$VENV/bin/hapa-trellis" ]]; then
    "$PYTHON_BIN" -m venv "$VENV"
    "$VENV/bin/python" -m pip install --upgrade pip
    "$VENV/bin/python" -m pip install -e "$ROOT"
  fi
}

ensure_electron_deps() {
  if [[ ! -x "$ROOT/node_modules/.bin/electron" ]]; then
    if ! command -v npm >/dev/null 2>&1; then
      echo "npm is required for the Electron desktop shell." >&2
      exit 1
    fi
    npm install --prefix "$ROOT"
  fi
}

ACTION="${1:---doctor}"
case "$ACTION" in
  --doctor)
    echo "root=$ROOT"
    "$PYTHON_BIN" --version
    echo "token_path=$ROOT/.node_token"
    echo "artifact_root=${HAPA_TRELLIS_ARTIFACT_ROOT:-$HOME/hapa_artifacts/hapa-trellis}"
    ;;
  --setup)
    ensure_venv
    ;;
  --run)
    ensure_venv
    HAPA_TRELLIS_ROOT="$ROOT" exec "$VENV/bin/hapa-trellis" serve
    ;;
  --electron|--desktop)
    ensure_venv
    ensure_electron_deps
    HAPA_TRELLIS_ROOT="$ROOT" exec npm --prefix "$ROOT" run electron
    ;;
  --open)
    open "http://${HAPA_TRELLIS_HOST:-127.0.0.1}:${HAPA_TRELLIS_PORT:-8750}/?cacheBust=$(date +%s)"
    ;;
  --test)
    ensure_venv
    HAPA_TRELLIS_ROOT="$ROOT" "$VENV/bin/python" "$ROOT/tests/run_baseline.py"
    ;;
  *)
    usage
    exit 2
    ;;
esac
