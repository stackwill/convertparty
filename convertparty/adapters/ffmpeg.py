from __future__ import annotations

from pathlib import Path


def build_ffmpeg_command(source: Path, dest: Path) -> list[str]:
    return ["ffmpeg", "-y", "-i", str(source), str(dest)]
