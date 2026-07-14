#!/usr/bin/env bash
set -eo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"
PORT="${HAPA_TRELLIS_TEST_PORT:-18752}"
INPUT_DIR="$ROOT/data/test_inputs"
OUTPUT_DIR="$ROOT/data/test_outputs"

if [[ ! -x "$VENV/bin/hapa-trellis" ]]; then
  echo "Missing venv. Run scripts/launch_hapa_trellis.sh --setup first." >&2
  exit 1
fi

mkdir -p "$INPUT_DIR" "$OUTPUT_DIR"
"$VENV/bin/python" - <<'PY'
from pathlib import Path
import struct
import zlib


def write_png(path, width, height, color_a, color_b):
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            t = (x + y) / max(1, width + height - 2)
            r = int(color_a[0] * (1 - t) + color_b[0] * t)
            g = int(color_a[1] * (1 - t) + color_b[1] * t)
            b = int(color_a[2] * (1 - t) + color_b[2] * t)
            row.extend([r, g, b])
        rows.append(bytes(row))
    raw = b''.join(rows)
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 9))
    png += chunk(b'IEND', b'')
    path.write_bytes(png)

root = Path('/Users/calderwong/Desktop/hapa-trellis/data/test_inputs')
write_png(root / 'hapa_trellis_gradient.png', 96, 96, (92, 35, 180), (48, 220, 255))
write_png(root / 'hapa_trellis_orb.png', 96, 96, (255, 190, 64), (118, 40, 220))
PY

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Port $PORT is already occupied" >&2
  lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >&2 || true
  exit 1
fi

HAPA_TRELLIS_ROOT="$ROOT" HAPA_TRELLIS_PORT="$PORT" "$VENV/bin/hapa-trellis" serve >"$OUTPUT_DIR/server-$PORT.log" 2>&1 &
SERVER_PID="$!"
cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT

DEADLINE=$((SECONDS + 30))
until curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; do
  if (( SECONDS > DEADLINE )); then
    cat "$OUTPUT_DIR/server-$PORT.log" >&2 || true
    exit 1
  fi
  sleep 1
done

TOKEN="$(cat "$ROOT/.node_token")"
"$VENV/bin/hapa-trellis" --base-url "http://127.0.0.1:$PORT" --token "$TOKEN" generate \
  --image-path "$INPUT_DIR/hapa_trellis_gradient.png" \
  --output-format glb \
  --quality standard \
  --pipeline-type 512 \
  --texture-size 1024 \
  --seed 101 \
  --wait >"$OUTPUT_DIR/generate_gradient_glb.json"
"$VENV/bin/hapa-trellis" --base-url "http://127.0.0.1:$PORT" --token "$TOKEN" generate \
  --image-path "$INPUT_DIR/hapa_trellis_orb.png" \
  --output-format obj \
  --quality draft \
  --pipeline-type 512 \
  --texture-size 512 \
  --seed 202 \
  --wait >"$OUTPUT_DIR/generate_orb_obj.json"

"$VENV/bin/python" - <<'PY'
import json
from pathlib import Path
root = Path('/Users/calderwong/Desktop/hapa-trellis/data/test_outputs')
for name in ['generate_gradient_glb.json', 'generate_orb_obj.json']:
    payload = json.loads((root / name).read_text())
    task = payload['task']
    result = task['result']
    print(json.dumps({
        'file': name,
        'task_id': task['task_id'],
        'status': task['status'],
        'asset_id': result['asset_id'],
        'asset_path': result['asset_path'],
        'card_id': result.get('card_id'),
        'card_path': result.get('card_path'),
        'sha256': result['asset_sha256'],
    }, indent=2, sort_keys=True))
PY
