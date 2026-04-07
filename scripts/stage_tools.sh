#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="$ROOT/build/tools/linux-x86_64"
BIN="$TARGET/bin"
LIB="$TARGET/lib"
ETC="$TARGET/etc"
SHARE="$TARGET/share"
CACHE="$TARGET/cache"
mkdir -p "$BIN" "$LIB" "$ETC" "$SHARE" "$CACHE"

copy_libs() {
  local source="$1"
  ldd "$source" 2>/dev/null | grep -o '/[^[:space:]]\+' | while read -r lib; do
    [[ -f "$lib" ]] || continue
    cp -Lf "$lib" "$LIB/$(basename "$lib")"
  done
}

copy_binary() {
  local source="$1"
  local alias_name="$2"
  cp -Lf "$source" "$BIN/$alias_name"
  chmod +x "$BIN/$alias_name"
  copy_libs "$source"
}

copy_tool() {
  local name="$1"
  local source="$2"
  if [[ -n "$source" ]]; then
    copy_binary "$source" "$name"
  fi
}

rm -rf "$TARGET"
mkdir -p "$BIN" "$LIB" "$ETC" "$SHARE" "$CACHE"

copy_tool ffmpeg "$(command -v ffmpeg || true)"
copy_tool magick "$(command -v magick || true)"
copy_tool pandoc "$(command -v pandoc || true)"
copy_tool tectonic "$(command -v tectonic || true)"

if [[ -x /usr/lib/7zip/7z ]]; then
  copy_binary /usr/lib/7zip/7z 7z
fi

if [[ -d /etc/ImageMagick-7 ]]; then
  cp -a /etc/ImageMagick-7 "$ETC/"
fi
if [[ -d /usr/lib/ImageMagick-7.1.2 ]]; then
  cp -a /usr/lib/ImageMagick-7.1.2 "$LIB/"
fi
if [[ -d /usr/share/ImageMagick-7 ]]; then
  cp -a /usr/share/ImageMagick-7 "$SHARE/"
fi
if [[ -d "$HOME/.cache/Tectonic" ]]; then
  cp -a "$HOME/.cache/Tectonic" "$CACHE/"
fi

printf 'staged tools in %s\n' "$TARGET"
