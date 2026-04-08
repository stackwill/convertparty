from __future__ import annotations

from pathlib import Path


def build_calibre_command(source: Path, dest: Path) -> list[str]:
    return ["ebook-convert", str(source), str(dest)]


def build_ebook_convert_command(source: Path, dest: Path) -> list[str]:
    return build_calibre_command(source, dest)
