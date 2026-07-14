#!/usr/bin/env bash
set -eo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"
PORT="${HAPA_TRELLIS_REAL_PORT:-18754}"
INPUT_IMAGE="${HAPA_TRELLIS_REAL_INPUT:-/Users/calderwong/Desktop/Project Cymatica_Vision/cymatica/hapa-trellis-mac-3d-generation/upstream/trellis-mac/assets/shoe_input.png}"
OUTPUT_DIR="$ROOT/data/test_outputs"
SERVER_LOG="$OUTPUT_DIR/real_trellis_server-$PORT.log"
SUBMIT_JSON="$OUTPUT_DIR/real_trellis_submit.json"
STATUS_JSON="$OUTPUT_DIR/real_trellis_status.json"
FINAL_JSON="$OUTPUT_DIR/real_trellis_final.json"
POLL_INTERVAL_SECONDS="${POLL_INTERVAL_SECONDS:-15}"
POLL_TIMEOUT_SECONDS="${POLL_TIMEOUT_SECONDS:-7200}"

mkdir -p "$OUTPUT_DIR"

if [[ ! -x "$VENV/bin/hapa-trellis" ]]; then
  echo "Missing venv. Run scripts/launch_hapa_trellis.sh --setup first." >&2
  exit 1
fi

if [[ ! -f "$INPUT_IMAGE" ]]; then
  echo "Missing input image: $INPUT_IMAGE" >&2
  exit 1
fi

"$ROOT/scripts/check_trellis_model_access.sh"

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Port $PORT is already occupied" >&2
  lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >&2 || true
  exit 1
fi

HAPA_TRELLIS_ROOT="$ROOT" \
HAPA_TRELLIS_PORT="$PORT" \
HAPA_TRELLIS_ENGINE=trellis-mac \
"$VENV/bin/hapa-trellis" serve >"$SERVER_LOG" 2>&1 &
SERVER_PID="$!"

cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT

DEADLINE=$((SECONDS + 45))
until curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; do
  if (( SECONDS > DEADLINE )); then
    cat "$SERVER_LOG" >&2 || true
    echo "Server did not start" >&2
    exit 1
  fi
  sleep 1
done

TOKEN="$(cat "$ROOT/.node_token")"
"$VENV/bin/hapa-trellis" \
  --base-url "http://127.0.0.1:$PORT" \
  --token "$TOKEN" \
  --timeout 60 \
  generate \
  --image-path "$INPUT_IMAGE" \
  --output-format glb \
  --quality standard \
  --pipeline-type 512 \
  --texture-size 512 \
  --seed 303 \
  --engine trellis-mac \
  --no-texture >"$SUBMIT_JSON"

TASK_ID="$($VENV/bin/python - <<PY
import json
from pathlib import Path
payload = json.loads(Path('$SUBMIT_JSON').read_text())
print(payload['task']['task_id'])
PY
)"

echo "Queued real trellis-mac task: $TASK_ID"
echo "Input: $INPUT_IMAGE"
echo "Server log: $SERVER_LOG"

DEADLINE=$((SECONDS + POLL_TIMEOUT_SECONDS))
while true; do
  "$VENV/bin/hapa-trellis" \
    --base-url "http://127.0.0.1:$PORT" \
    --token "$TOKEN" \
    --timeout 60 \
    task-get --task-id "$TASK_ID" >"$STATUS_JSON"

  "$VENV/bin/python" - <<PY
import json
from pathlib import Path
payload = json.loads(Path('$STATUS_JSON').read_text())['task']
print(f"{payload['task_id']} | {payload['status']} | {payload['stage']} | {int(float(payload.get('progress') or 0) * 100)}%")
if payload.get('error'):
    print(payload['error'])
PY

  STATUS="$($VENV/bin/python - <<PY
import json
from pathlib import Path
print(json.loads(Path('$STATUS_JSON').read_text())['task']['status'])
PY
)"

  if [[ "$STATUS" == "succeeded" ]]; then
    cp "$STATUS_JSON" "$FINAL_JSON"
    cat "$FINAL_JSON"
    exit 0
  fi
  if [[ "$STATUS" == "failed" ]]; then
    cp "$STATUS_JSON" "$FINAL_JSON"
    cat "$FINAL_JSON" >&2
    echo "Server log tail:" >&2
    tail -80 "$SERVER_LOG" >&2 || true
    exit 1
  fi
  if (( SECONDS > DEADLINE )); then
    cp "$STATUS_JSON" "$FINAL_JSON"
    cat "$FINAL_JSON" >&2
    echo "Timed out waiting for $TASK_ID" >&2
    exit 1
  fi
  sleep "$POLL_INTERVAL_SECONDS"
done
