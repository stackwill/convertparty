from __future__ import annotations

from pathlib import Path


_LOSSY_OUTPUTS = {"jpg", "jpeg", "webp", "avif", "heic", "heif", "jxl", "jp2"}


def build_magick_command(
    source: Path,
    dest: Path,
    *,
    conversion_options: dict[str, str] | None = None,
) -> list[str]:
    cmd = ["magick", str(source)]
    options = conversion_options or {}
    if dest.suffix.lower().lstrip(".") in _LOSSY_OUTPUTS:
        quality = options.get("image_quality", "").strip()
        if quality:
            cmd.extend(["-quality", quality])
    cmd.append(str(dest))
    return cmd
