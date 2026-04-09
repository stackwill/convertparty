from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from convertparty.adapters.common import AdapterError, run_subprocess

def build_pdftotext_command(source: Path, dest: Path) -> list[str]:
    return ["pdftotext", "-layout", str(source), str(dest)]


_PDFTOCAIRO_FLAGS = {
    "png": "-png",
    "jpg": "-jpeg",
    "jpeg": "-jpeg",
    "tiff": "-tiff",
    "svg": "-svg",
    "ps": "-ps",
    "eps": "-eps",
}
_SINGLE_FILE_OUTPUTS = {"png", "jpg", "jpeg", "tiff"}
_MULTIPAGE_BUNDLE_OUTPUTS = {"png", "jpg", "jpeg", "tiff", "svg", "eps"}


def build_pdftocairo_command(source: Path, dest: Path, output_ext: str) -> list[str]:
    ext = output_ext.lower().lstrip(".")
    flag = _PDFTOCAIRO_FLAGS[ext]
    cmd = ["pdftocairo", flag]
    if ext in _SINGLE_FILE_OUTPUTS:
        cmd.extend(["-f", "1", "-l", "1", "-singlefile"])
    if ext == "jpg":
        ext = "jpeg"
    output_target = dest.with_suffix("") if ext in {"png", "jpeg", "tiff"} else dest
    cmd.extend([str(source), str(output_target)])
    return cmd


def build_pdftocairo_page_command(source: Path, dest: Path, output_ext: str, page_number: int) -> list[str]:
    ext = output_ext.lower().lstrip(".")
    flag = _PDFTOCAIRO_FLAGS[ext]
    cmd = ["pdftocairo", flag, "-f", str(page_number), "-l", str(page_number)]
    if ext in _SINGLE_FILE_OUTPUTS:
        cmd.append("-singlefile")
    if ext == "jpg":
        ext = "jpeg"
    output_target = dest.with_suffix("") if ext in {"png", "jpeg", "tiff"} else dest
    cmd.extend([str(source), str(output_target)])
    return cmd


def build_pdfinfo_command(source: Path) -> list[str]:
    return ["pdfinfo", str(source)]


def pdf_page_count(source: Path, *, env: dict[str, str] | None = None) -> int:
    result = run_subprocess(build_pdfinfo_command(source), env=env)
    for line in result.stdout.splitlines():
        if not line.startswith("Pages:"):
            continue
        raw_value = line.split(":", 1)[1].strip()
        try:
            return int(raw_value)
        except ValueError as exc:
            raise AdapterError(f"could not parse page count for {source.name}") from exc
    raise AdapterError(f"could not determine page count for {source.name}")


def _page_artifacts(root: Path, prefix: str, output_ext: str) -> list[Path]:
    ext = output_ext.lower().lstrip(".")
    if ext == "jpg":
        ext = "jpeg"
    candidates = [path for path in sorted(root.iterdir()) if path.is_file()]
    results: list[Path] = []
    for path in candidates:
        name = path.name
        if ext == "jpeg":
            if not (name.startswith(prefix) and path.suffix.lower() in {".jpg", ".jpeg"}):
                continue
        elif ext == "tiff":
            if not (name.startswith(prefix) and path.suffix.lower() in {".tif", ".tiff"}):
                continue
        elif ext in {"svg", "eps"}:
            if not name.startswith(prefix):
                continue
        else:
            if not (name.startswith(prefix) and path.suffix.lower() == f".{ext}"):
                continue
        results.append(path)
    return results


def _render_page_output(
    source: Path,
    workdir: Path,
    output_ext: str,
    page_number: int,
    *,
    env: dict[str, str] | None = None,
) -> Path:
    ext = output_ext.lower().lstrip(".")
    normalized_ext = "jpg" if ext == "jpeg" else ext
    if normalized_ext == "tiff":
        normalized_ext = "tiff"
    dest = workdir / f"page-{page_number:04d}.{normalized_ext}"
    run_subprocess(build_pdftocairo_page_command(source, dest, ext, page_number), env=env)
    candidates = [dest]
    if ext in {"jpg", "jpeg"}:
        candidates.insert(0, dest.with_suffix(".jpg"))
        candidates.insert(1, dest.with_suffix(".jpeg"))
    if ext == "tiff":
        candidates.insert(0, dest.with_suffix(".tif"))
        candidates.insert(1, dest.with_suffix(".tiff"))
    expected = next((candidate for candidate in candidates if candidate.exists()), None)
    if expected is None:
        fallback_prefix = dest.stem
        artifacts = _page_artifacts(workdir, fallback_prefix, ext)
        if len(artifacts) == 1:
            expected = artifacts[0]
    if expected is None:
        raise AdapterError(f"pdftocairo did not create page {page_number} output for {source.name}")
    if expected != dest:
        expected.replace(dest)
    return dest


def _zip_page_artifacts(paths: list[Path], dest: Path) -> Path:
    archive_path = dest.with_suffix(".zip")
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(archive_path, "w") as archive:
        for path in paths:
            archive.write(path, arcname=path.name)
    return archive_path


def convert_with_pdftocairo(
    source: Path,
    dest: Path,
    *,
    output_ext: str,
    env: dict[str, str] | None = None,
) -> Path:
    ext = output_ext.lower().lstrip(".")
    if ext not in _PDFTOCAIRO_FLAGS:
        raise AdapterError(f"unsupported pdftocairo output: {output_ext}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    page_count = pdf_page_count(source, env=env)
    if page_count > 1 and ext in _MULTIPAGE_BUNDLE_OUTPUTS:
        with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
            workdir = Path(tmpdir)
            artifacts = [
                _render_page_output(source, workdir, ext, page_number, env=env)
                for page_number in range(1, page_count + 1)
            ]
            return _zip_page_artifacts(artifacts, dest)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        temp_dest = Path(tmpdir) / dest.name
        run_subprocess(build_pdftocairo_command(source, temp_dest, ext), env=env)
        candidates = [temp_dest]
        if ext == "jpg":
            candidates.insert(0, temp_dest.with_suffix(".jpg"))
        if ext == "jpeg":
            candidates.insert(0, temp_dest.with_suffix(".jpg"))
        if ext == "tiff":
            candidates.insert(0, temp_dest.with_suffix(".tif"))
        expected = next((candidate for candidate in candidates if candidate.exists()), None)
        if expected is None:
            raise AdapterError(f"pdftocairo did not create expected output for {source.name}")
        expected.replace(dest)
        return dest
