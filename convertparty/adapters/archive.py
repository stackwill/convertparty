from __future__ import annotations

from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
import re
import tarfile
import zipfile

from convertparty.adapters.common import AdapterError, run_subprocess


_WINDOWS_DRIVE_RE = re.compile(r"^[a-zA-Z]:[/\\\\]")


def _is_safe_member_path(name: str) -> bool:
    normalized = name.replace("\\", "/")
    if not normalized or normalized.startswith("/") or normalized.startswith("../"):
        return False
    if _WINDOWS_DRIVE_RE.match(name):
        return False
    return ".." not in PurePosixPath(normalized).parts


def _validate_archive_members(source: Path, *, env: dict[str, str] | None = None) -> None:
    result = run_subprocess(["7z", "l", "-slt", str(source)], env=env)
    for line in result.stdout.splitlines():
        if not line.startswith("Path = "):
            continue
        member = line.split(" = ", 1)[1].strip()
        if member and member != str(source) and not _is_safe_member_path(member):
            raise AdapterError(f"archive contains unsafe path: {member}")


def extract_archive(source: Path, dest_dir: Path, *, env: dict[str, str] | None = None) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    _validate_archive_members(source, env=env)
    run_subprocess(["7z", "x", "-y", f"-o{dest_dir}", str(source)], env=env)


def _archive_paths(source_dir: Path) -> list[Path]:
    return sorted(
        (path for path in source_dir.rglob("*")),
        key=lambda path: (len(path.relative_to(source_dir).parts), path.is_file(), path.as_posix()),
    )


def _write_zip_archive(source_dir: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in _archive_paths(source_dir):
            archive.write(path, path.relative_to(source_dir).as_posix())


def _write_tar_archive(source_dir: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(dest, "w") as archive:
        for path in _archive_paths(source_dir):
            archive.add(path, arcname=path.relative_to(source_dir).as_posix(), recursive=False)


def _compress_tar_with_7z(tar_path: Path, dest: Path, compression: str, *, env: dict[str, str] | None = None) -> None:
    run_subprocess(["7z", "a", f"-t{compression}", str(dest), str(tar_path)], env=env)


def _write_compressed_tar_archive(
    source_dir: Path,
    dest: Path,
    compression: str,
    *,
    env: dict[str, str] | None = None,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        tar_path = Path(tmpdir) / "archive.tar"
        _write_tar_archive(source_dir, tar_path)
        _compress_tar_with_7z(tar_path, dest, compression, env=env)


def write_archive(
    source_dir: Path,
    dest: Path,
    output_ext: str,
    *,
    env: dict[str, str] | None = None,
) -> None:
    ext = output_ext.lower().lstrip(".")
    if ext == "zip":
        _write_zip_archive(source_dir, dest)
        return
    if ext == "7z":
        dest.parent.mkdir(parents=True, exist_ok=True)
        run_subprocess(["7z", "a", "-t7z", str(dest), "."], cwd=source_dir, env=env)
        return
    if ext == "tar":
        _write_tar_archive(source_dir, dest)
        return
    if ext == "tar.gz":
        _write_compressed_tar_archive(source_dir, dest, "gzip", env=env)
        return
    if ext == "tar.xz":
        _write_compressed_tar_archive(source_dir, dest, "xz", env=env)
        return
    if ext == "tar.bz2":
        _write_compressed_tar_archive(source_dir, dest, "bzip2", env=env)
        return
    if ext == "tar.zst":
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tarfile.open(dest, "w:zst") as archive:
            for path in _archive_paths(source_dir):
                archive.add(path, arcname=path.relative_to(source_dir).as_posix(), recursive=False)
        return
    raise AdapterError(f"unsupported archive output: {output_ext}")


def convert_archive(
    source: Path,
    dest: Path,
    *,
    output_ext: str,
    env: dict[str, str] | None = None,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        extracted_root = Path(tmpdir) / "extracted"
        extract_archive(source, extracted_root, env=env)
        write_archive(extracted_root, dest, output_ext, env=env)
