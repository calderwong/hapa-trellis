#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"
PORT="${HAPA_TRELLIS_PORT:-8750}"
START_TIMEOUT_SECONDS="${START_TIMEOUT_SECONDS:-30}"
POLL_TIMEOUT_SECONDS="${POLL_TIMEOUT_SECONDS:-120}"
POLL_INTERVAL_SECONDS="${POLL_INTERVAL_SECONDS:-1}"

if [[ ! -x "$VENV/bin/hapa-trellis" ]]; then
  echo "Missing venv. Run scripts/launch_hapa_trellis.sh --setup first." >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
cleanup() {
  if [[ -n "${SERVER_PID:-}" ]]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

"$VENV/bin/python" - <<PY
from pathlib import Path
Path('$TMP_DIR/input.png').write_bytes(b'\x89PNG\r\n\x1a\n')
PY

HAPA_TRELLIS_ROOT="$ROOT" \
HAPA_TRELLIS_PORT="$PORT" \
HAPA_TRELLIS_DATA_DIR="$TMP_DIR/data" \
HAPA_TRELLIS_ARTIFACT_ROOT="$TMP_DIR/artifacts" \
HAPA_TRELLIS_TOKEN_PATH="$TMP_DIR/.node_token" \
"$VENV/bin/hapa-trellis" serve >"$TMP_DIR/server.log" 2>&1 &
SERVER_PID="$!"

DEADLINE=$((SECONDS + START_TIMEOUT_SECONDS))
until curl -fsS "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; do
  if (( SECONDS > DEADLINE )); then
    cat "$TMP_DIR/server.log" >&2 || true
    echo "Server did not start" >&2
    exit 1
  fi
  sleep 1
done

TOKEN="$(cat "$TMP_DIR/.node_token")"
TASK_JSON="$TMP_DIR/task.json"
"$VENV/bin/hapa-trellis" --base-url "http://127.0.0.1:$PORT" --token "$TOKEN" generate --image-path "$TMP_DIR/input.png" >"$TASK_JSON"
TASK_ID="$("$VENV/bin/python" - <<PY
import json
print(json.load(open('$TASK_JSON'))['task']['task_id'])
PY
)"

DEADLINE=$((SECONDS + POLL_TIMEOUT_SECONDS))
while true; do
  STATUS_JSON="$TMP_DIR/status.json"
  "$VENV/bin/hapa-trellis" --base-url "http://127.0.0.1:$PORT" --token "$TOKEN" task-get --task-id "$TASK_ID" >"$STATUS_JSON"
  STATUS="$("$VENV/bin/python" - <<PY
import json
print(json.load(open('$STATUS_JSON'))['task']['status'])
PY
)"
  if [[ "$STATUS" == "succeeded" ]]; then
    cat "$STATUS_JSON"
    exit 0
  fi
  if [[ "$STATUS" == "failed" ]]; then
    cat "$STATUS_JSON" >&2
    exit 1
  fi
  if (( SECONDS > DEADLINE )); then
    cat "$STATUS_JSON" >&2
    echo "Timed out waiting for task $TASK_ID" >&2
    exit 1
  fi
  sleep "$POLL_INTERVAL_SECONDS"
done
