from __future__ import annotations

from pathlib import Path


def build_pandoc_command(source: Path, dest: Path) -> list[str]:
    cmd = ["pandoc", str(source)]
    if dest.suffix.lower() == ".pdf":
        cmd.append("--pdf-engine=tectonic")
    cmd.extend(["-o", str(dest)])
    return cmd
