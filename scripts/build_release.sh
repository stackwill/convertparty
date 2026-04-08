#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python}"
SFX_PATH="$ROOT/dist/convertparty-sfx.py"
PAYLOAD_PATH="$ROOT/dist/payload.tar.gz"
DOCKER_IMAGE_REF="${DOCKER_IMAGE_REF:-convertparty:local}"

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

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "[build] docker available; building image smoke artifact"
  docker build -t "$DOCKER_IMAGE_REF" .
  echo "[build] running docker smoke check"
  docker run --rm "$DOCKER_IMAGE_REF" yq -n '.build = "ok"' >/dev/null
else
  echo "[build] docker unavailable or unusable; skipping docker image smoke check"
fi

echo "[build] artifacts ready"
du -sh "$SFX_PATH" "$PAYLOAD_PATH"
