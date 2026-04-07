from __future__ import annotations

from pathlib import Path


def build_7z_command(source: Path, dest: Path) -> list[str]:
    return ["7z", "a", str(dest), str(source)]
