from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from convertparty.adapters.common import AdapterError
from convertparty.adapters.imagemagick import build_magick_command


def detect_raw_tool() -> str | None:
    for name in ("dcraw_emu", "dcraw"):
        path = shutil.which(name)
        if path:
            return path
    return None


def build_dcraw_command(source: Path) -> list[str]:
    tool = detect_raw_tool()
    if tool is None:
        raise AdapterError(f"raw conversion is not enabled for {source.name}")
    tool_name = Path(tool).name
    if tool_name == "dcraw_emu":
        return [tool_name, "-T", "-Z", "-", str(source)]
    return [tool_name, "-T", "-c", str(source)]


def _decode_raw_to_tiff(source: Path, dest: Path, *, env: dict[str, str] | None = None) -> None:
    with dest.open("wb") as handle:
        try:
            subprocess.run(
                build_dcraw_command(source),
                check=True,
                env=env,
                stdout=handle,
                stderr=subprocess.PIPE,
            )
        except subprocess.CalledProcessError as exc:
            stderr = exc.stderr.decode("utf-8", errors="replace").strip() if exc.stderr else ""
            raise AdapterError(stderr or f"raw conversion failed for {source.name}") from exc


def convert_raw_image(source: Path, dest: Path, *, env: dict[str, str] | None = None) -> None:
    output_ext = dest.suffix.lower().lstrip(".")
    if output_ext == "tif":
        output_ext = "tiff"
    if output_ext not in {"tiff", "png", "jpg", "jpeg", "webp"}:
        raise AdapterError(f"unsupported raw output: {dest.suffix or dest.name}")

    if output_ext == "tiff":
        _decode_raw_to_tiff(source, dest, env=env)
        return

    if shutil.which("magick") is None:
        raise AdapterError(f"raw conversion to {output_ext} requires ImageMagick")

    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        intermediate = Path(tmpdir) / (source.stem + ".tiff")
        _decode_raw_to_tiff(source, intermediate, env=env)
        try:
            subprocess.run(
                build_magick_command(intermediate, dest),
                check=True,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            stderr = exc.stderr.strip() if exc.stderr else ""
            raise AdapterError(stderr or f"raw post-processing failed for {source.name}") from exc
