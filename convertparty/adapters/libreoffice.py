from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from convertparty.adapters.common import AdapterError, run_subprocess


_SOFFICE_FILTERS = {
    "csv": "csv:Text - txt - csv (StarCalc)",
    "docx": "docx:MS Word 2007 XML",
    "html": "html:XHTML Writer File",
    "ods": "ods:calc8",
    "odt": "odt:writer8",
    "odp": "odp:impress8",
    "pdf": "pdf",
    "pptx": "pptx:Impress MS PowerPoint 2007 XML",
    "rtf": "rtf",
    "txt": "txt:Text",
    "xlsx": "xlsx:Calc MS Excel 2007 XML",
}


def build_soffice_command(source: Path, out_dir: Path, output_ext: str) -> list[str]:
    ext = output_ext.lower().lstrip(".")
    return [
        "soffice",
        "--headless",
        "--convert-to",
        _SOFFICE_FILTERS.get(ext, ext),
        "--outdir",
        str(out_dir),
        str(source),
    ]


def convert_with_soffice(
    source: Path,
    dest: Path,
    *,
    output_ext: str | None = None,
    env: dict[str, str] | None = None,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        out_dir = Path(tmpdir)
        target_ext = (output_ext or dest.suffix).lower().lstrip(".")
        run_subprocess(build_soffice_command(source, out_dir, target_ext), env=env)
        expected = out_dir / f"{source.stem}.{target_ext}"
        if expected.exists():
            expected.replace(dest)
            return
        matches = sorted(out_dir.glob(f"{source.stem}.*"))
        if len(matches) == 1:
            matches[0].replace(dest)
            return
        raise AdapterError(f"soffice did not create expected output for {source.name}")
