from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory

from convertparty.adapters.common import AdapterError, run_subprocess


_TESSERACT_SUFFIXES = {
    "txt": ".txt",
    "pdf": ".pdf",
    "hocr": ".hocr",
    "tsv": ".tsv",
}
_PSM_VALUES = {"3", "4", "6", "7", "8", "11", "12", "13"}


@lru_cache(maxsize=1)
def list_tesseract_languages() -> tuple[str, ...]:
    result = run_subprocess(["tesseract", "--list-langs"])
    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not lines:
        return ()
    if lines[0].lower().startswith("list of available languages"):
        lines = lines[1:]
    return tuple(lines)


def build_tesseract_command(
    source: Path,
    output_base: Path,
    output_ext: str,
    *,
    conversion_options: dict[str, str] | None = None,
) -> list[str]:
    ext = output_ext.lower().lstrip(".")
    options = conversion_options or {}
    cmd = ["tesseract", str(source), str(output_base)]
    language = options.get("ocr_language", "").strip()
    if language:
        cmd.extend(["-l", language])
    psm = options.get("ocr_page_segmentation", "").strip()
    if psm:
        if psm not in _PSM_VALUES:
            raise AdapterError("invalid OCR page segmentation mode")
        cmd.extend(["--psm", psm])
    if ext == "txt":
        return cmd
    return [*cmd, ext]


def convert_with_tesseract(
    source: Path,
    dest: Path,
    *,
    output_ext: str,
    conversion_options: dict[str, str] | None = None,
    env: dict[str, str] | None = None,
) -> None:
    ext = output_ext.lower().lstrip(".")
    suffix = _TESSERACT_SUFFIXES.get(ext)
    if suffix is None:
        raise AdapterError(f"unsupported tesseract output: {output_ext}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        output_base = Path(tmpdir) / source.stem
        run_subprocess(
            build_tesseract_command(source, output_base, ext, conversion_options=conversion_options),
            env=env,
            timeout=1800,
        )
        expected = output_base.with_suffix(suffix)
        if not expected.exists():
            raise AdapterError(f"tesseract did not create expected output for {source.name}")
        expected.replace(dest)
