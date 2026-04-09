#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="$ROOT/build/tools/linux-x86_64"
BIN="$TARGET/bin"
LIB="$TARGET/lib"
ETC="$TARGET/etc"
SHARE="$TARGET/share"
CACHE="$TARGET/cache"
OPT="$TARGET/opt"
mkdir -p "$BIN" "$LIB" "$ETC" "$SHARE" "$CACHE" "$OPT"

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

copy_tree_trimmed() {
  local source="$1"
  local target="$2"
  shift 2
  local removal

  rm -rf "$target"
  cp -a "$source" "$target"
  for removal in "$@"; do
    rm -rf "$target/$removal"
  done
}

materialize_absolute_links() {
  local root="$1"
  local link_path
  local target_path

  while IFS= read -r -d '' link_path; do
    target_path="$(readlink "$link_path" || true)"
    [[ "$target_path" = /* ]] || continue
    [[ -e "$target_path" ]] || continue
    rm -f "$link_path"
    cp -Lf "$target_path" "$link_path"
  done < <(find "$root" -type l -print0)
}

write_shell_wrapper() {
  local target="$1"
  cat >"$target" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export LD_LIBRARY_PATH="${ROOT}/opt/libreoffice/program${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
exec "${ROOT}/opt/libreoffice/program/soffice" "$@"
EOF
  chmod +x "$target"
}

write_calibre_wrapper() {
  local target="$1"
  cat >"$target" <<'EOF'
#!/usr/bin/env python3
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CALIBRE_ROOT = ROOT / "opt" / "calibre"
CALIBRE_LIB = CALIBRE_ROOT / "lib"
CALIBRE_SHARE = CALIBRE_ROOT / "share" / "calibre"
CALIBRE_PLUGINS = CALIBRE_LIB / "calibre" / "plugins"

os.environ.setdefault("CALIBRE_PYTHON_PATH", str(CALIBRE_LIB))
os.environ.setdefault("CALIBRE_RESOURCES_PATH", str(CALIBRE_SHARE))
os.environ.setdefault("CALIBRE_EXTENSIONS_PATH", str(CALIBRE_PLUGINS))
os.environ.setdefault("CALIBRE_EXECUTABLES_PATH", str(ROOT / "bin"))
sys.path.insert(0, str(CALIBRE_LIB))
sys.resources_location = str(CALIBRE_SHARE)
sys.extensions_location = str(CALIBRE_PLUGINS)
sys.executables_location = str(ROOT / "bin")
sys.system_plugins_location = str(CALIBRE_SHARE / "system-plugins")

from calibre.ebooks.conversion.cli import main

raise SystemExit(main())
EOF
  chmod +x "$target"
}

write_7z_wrapper() {
  local target="$1"
  cat >"$target" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec "${ROOT}/opt/7zip/7z" "$@"
EOF
  chmod +x "$target"
}

write_yq_wrapper() {
  local target="$1"
  local entrypoint="$2"
  cat >"$target" <<EOF
#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "pylib"))

from yq import ${entrypoint}

raise SystemExit(${entrypoint}())
EOF
  chmod +x "$target"
}

stage_7zip() {
  local source="/usr/lib/7zip"
  local target="$OPT/7zip"
  [[ -d "$source" ]] || return 0
  rm -rf "$target"
  cp -a "$source" "$target"
  copy_libs "$source/7z"
  if [[ -f "$source/7z.so" ]]; then
    copy_libs "$source/7z.so"
  fi
  write_7z_wrapper "$BIN/7z"
}

stage_libreoffice() {
  local source="/usr/lib/libreoffice"
  local target="$OPT/libreoffice"
  [[ -d "$source" ]] || return 0
  copy_tree_trimmed "$source" "$target" help sdk readmes
  if [[ -d /etc/libreoffice ]]; then
    rm -rf "$ETC/libreoffice"
    cp -a /etc/libreoffice "$ETC/"
  fi
  materialize_absolute_links "$target"
  write_shell_wrapper "$BIN/soffice"
  ln -sf soffice "$BIN/libreoffice"
}

stage_calibre() {
  local lib_source="/usr/lib/calibre"
  local share_source="/usr/share/calibre"
  local lib_target="$OPT/calibre/lib"
  local share_target="$OPT/calibre/share/calibre"
  [[ -d "$lib_source" && -d "$share_source" ]] || return 0

  rm -rf "$OPT/calibre"
  mkdir -p "$lib_target" "$share_target"
  cp -a "$lib_source/." "$lib_target/"
  cp -a "$share_source/." "$share_target/"
  rm -rf \
    "$share_target/content-server" \
    "$share_target/editor-help" \
    "$share_target/quick_start"
  write_calibre_wrapper "$BIN/ebook-convert"
}

rm -rf "$TARGET"
mkdir -p "$BIN" "$LIB" "$ETC" "$SHARE" "$CACHE" "$OPT"

copy_tool ffmpeg "$(command -v ffmpeg || true)"
copy_tool jq "$(command -v jq || true)"
copy_tool duckdb "$(command -v duckdb || true)"
copy_tool magick "$(command -v magick || true)"
copy_tool pandoc "$(command -v pandoc || true)"
copy_tool tectonic "$(command -v tectonic || true)"
copy_tool pdftotext "$(command -v pdftotext || true)"
copy_tool pdftocairo "$(command -v pdftocairo || true)"
copy_tool pdfinfo "$(command -v pdfinfo || true)"
copy_tool tesseract "$(command -v tesseract || true)"
copy_tool dcraw "$(command -v dcraw || true)"
copy_tool dcraw_emu "$(command -v dcraw_emu || true)"
write_yq_wrapper "$BIN/yq" "cli"
write_yq_wrapper "$BIN/xq" "xq_cli"
write_yq_wrapper "$BIN/tomlq" "tq_cli"
stage_7zip

stage_libreoffice
stage_calibre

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
