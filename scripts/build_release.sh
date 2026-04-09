#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python}"
SFX_PATH="$ROOT/dist/convertparty-sfx.py"
PAYLOAD_PATH="$ROOT/dist/payload.tar.gz"

cd "$ROOT"

echo "[build] checking python source"
"$PYTHON_BIN" -m compileall convertparty

echo "[build] staging native tools"
bash scripts/stage_tools.sh

echo "[build] building self-extracting archive"
"$PYTHON_BIN" scripts/build_sfx.py

if [[ ! -f "$SFX_PATH" ]]; then
  echo "[build] missing artifact: $SFX_PATH" >&2
  exit 1
fi

if [[ ! -f "$PAYLOAD_PATH" ]]; then
  echo "[build] missing artifact: $PAYLOAD_PATH" >&2
  exit 1
fi

echo "[build] artifacts ready"
du -sh "$SFX_PATH" "$PAYLOAD_PATH"
