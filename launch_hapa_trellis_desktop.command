#!/usr/bin/env bash
set -eo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LAUNCH_SCRIPT="$ROOT/scripts/launch_hapa_trellis.sh"

if [[ ! -f "$LAUNCH_SCRIPT" ]]; then
  echo "Missing launcher: $LAUNCH_SCRIPT" >&2
  read -r -p "Press Enter to close..." _
  exit 1
fi

echo "Starting .hapaTrellis Electron desktop shell..."
bash "$LAUNCH_SCRIPT" --electron
