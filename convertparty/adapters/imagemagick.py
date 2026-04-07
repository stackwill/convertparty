from __future__ import annotations

from pathlib import Path


def build_magick_command(source: Path, dest: Path) -> list[str]:
    return ["magick", str(source), str(dest)]
