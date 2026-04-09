#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/dist"

cd "$ROOT"

bash scripts/build_release.sh

cd "$DIST"
sha256sum convertparty-sfx.py payload.tar.gz > SHA256SUMS.txt

printf '\n[release] prepared artifacts:\n'
printf '  %s\n' "$DIST/convertparty-sfx.py"
printf '  %s\n' "$DIST/payload.tar.gz"
printf '  %s\n' "$DIST/SHA256SUMS.txt"

printf '\n[release] next steps:\n'
printf '  1. Draft a GitHub release in the web UI and upload the three files above, or\n'
printf '  2. Run:\n'
printf '     gh release create <tag> dist/convertparty-sfx.py dist/payload.tar.gz dist/SHA256SUMS.txt --draft --title <tag>\n'
