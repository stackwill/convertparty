from __future__ import annotations

from pathlib import Path


def build_soffice_command(source: Path, out_dir: Path) -> list[str]:
    return ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(source)]
