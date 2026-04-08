from __future__ import annotations

from pathlib import Path


def build_pdftotext_command(source: Path, dest: Path) -> list[str]:
    return ["pdftotext", "-layout", str(source), str(dest)]
