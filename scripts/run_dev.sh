#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-3923}"

cd "$ROOT"

exec "$PYTHON_BIN" -m convertparty.main --host "$HOST" --port "$PORT" --no-qr "$@"
