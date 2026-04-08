from __future__ import annotations

from pathlib import Path

from convertparty.adapters.common import AdapterError


def detect_raw_tool() -> str | None:
    return None


def convert_raw_image(source: Path, dest: Path, *, env: dict[str, str] | None = None) -> None:
    raise AdapterError(f"raw conversion is not enabled for {source.name}")
