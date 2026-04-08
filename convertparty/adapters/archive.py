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


def _archive_compression_level(conversion_options: dict[str, str] | None) -> int | None:
    if not conversion_options:
        return None
    raw_level = str(conversion_options.get("archive_compression_level", "")).strip()
    if not raw_level:
        return None
    try:
        level = int(raw_level)
    except ValueError as exc:
        raise AdapterError("invalid archive compression level") from exc
    if level < 0 or level > 9:
        raise AdapterError("invalid archive compression level")
    return level


def _write_zip_archive(source_dir: Path, dest: Path, *, compression_level: int | None = None) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, object] = {"compression": zipfile.ZIP_DEFLATED}
    if compression_level is not None:
        kwargs["compresslevel"] = compression_level
    with zipfile.ZipFile(dest, "w", **kwargs) as archive:
        for path in _archive_paths(source_dir):
            archive.write(path, path.relative_to(source_dir).as_posix())


def _write_tar_archive(source_dir: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(dest, "w") as archive:
        for path in _archive_paths(source_dir):
            archive.add(path, arcname=path.relative_to(source_dir).as_posix(), recursive=False)


def _compress_tar_with_7z(
    tar_path: Path,
    dest: Path,
    compression: str,
    *,
    compression_level: int | None = None,
    env: dict[str, str] | None = None,
) -> None:
    cmd = ["7z", "a", f"-t{compression}"]
    if compression_level is not None:
        cmd.append(f"-mx={compression_level}")
    cmd.extend([str(dest), str(tar_path)])
    run_subprocess(cmd, env=env)


def _write_compressed_tar_archive(
    source_dir: Path,
    dest: Path,
    compression: str,
    *,
    compression_level: int | None = None,
    env: dict[str, str] | None = None,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        tar_path = Path(tmpdir) / "archive.tar"
        _write_tar_archive(source_dir, tar_path)
        _compress_tar_with_7z(tar_path, dest, compression, compression_level=compression_level, env=env)


def _write_7z_archive(
    source_dir: Path,
    dest: Path,
    *,
    compression_level: int | None = None,
    env: dict[str, str] | None = None,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["7z", "a", "-t7z"]
    if compression_level is not None:
        cmd.append(f"-mx={compression_level}")
    cmd.extend([str(dest), "."])
    run_subprocess(cmd, cwd=source_dir, env=env)


def write_archive(
    source_dir: Path,
    dest: Path,
    output_ext: str,
    *,
    conversion_options: dict[str, str] | None = None,
    env: dict[str, str] | None = None,
) -> None:
    ext = output_ext.lower().lstrip(".")
    compression_level = _archive_compression_level(conversion_options)
    if ext == "zip":
        _write_zip_archive(source_dir, dest, compression_level=compression_level)
        return
    if ext == "7z":
        _write_7z_archive(source_dir, dest, compression_level=compression_level, env=env)
        return
    if ext == "tar":
        _write_tar_archive(source_dir, dest)
        return
    if ext == "tar.gz":
        _write_compressed_tar_archive(source_dir, dest, "gzip", compression_level=compression_level, env=env)
        return
    if ext == "tar.xz":
        _write_compressed_tar_archive(source_dir, dest, "xz", compression_level=compression_level, env=env)
        return
    if ext == "tar.bz2":
        _write_compressed_tar_archive(source_dir, dest, "bzip2", compression_level=compression_level, env=env)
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
    conversion_options: dict[str, str] | None = None,
    env: dict[str, str] | None = None,
) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        extracted_root = Path(tmpdir) / "extracted"
        extract_archive(source, extracted_root, env=env)
        write_archive(extracted_root, dest, output_ext, conversion_options=conversion_options, env=env)
