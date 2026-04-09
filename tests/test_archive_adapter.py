from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import tarfile
import zipfile

import pytest

import convertparty.adapters.archive as archive_adapter
from convertparty.adapters.archive import _is_safe_member_path, convert_archive, write_archive


def test_is_safe_member_path_rejects_traversal():
    assert _is_safe_member_path("folder/file.txt")
    assert not _is_safe_member_path("../escape.txt")
    assert not _is_safe_member_path("/absolute/file.txt")
    assert not _is_safe_member_path("folder/../escape.txt")


@pytest.mark.skipif(shutil.which("7z") is None, reason="7z is required for archive conversion")
def test_convert_archive_repackages_zip_to_tar_gz(tmp_path: Path):
    source_dir = tmp_path / "input"
    source_dir.mkdir()
    (source_dir / "hello.txt").write_text("hello")

    source_zip = tmp_path / "sample.zip"
    with zipfile.ZipFile(source_zip, "w") as archive:
        archive.write(source_dir / "hello.txt", arcname="hello.txt")

    dest_tar = tmp_path / "sample.tar.gz"
    convert_archive(source_zip, dest_tar, output_ext="tar.gz")

    with tarfile.open(dest_tar, "r:gz") as archive:
        members = archive.getnames()
        assert members == ["hello.txt"]
        payload = archive.extractfile("hello.txt")
        assert payload is not None
        assert payload.read().decode("utf-8") == "hello"


def test_write_archive_applies_archive_compression_level_to_zip(tmp_path: Path, monkeypatch):
    source_dir = tmp_path / "input"
    source_dir.mkdir()
    (source_dir / "hello.txt").write_text("hello", encoding="utf-8")

    recorded: dict[str, object] = {}
    real_zipfile = zipfile.ZipFile

    def spy_zipfile(*args, **kwargs):
        recorded["kwargs"] = kwargs.copy()
        return real_zipfile(*args, **kwargs)

    monkeypatch.setattr(archive_adapter.zipfile, "ZipFile", spy_zipfile)

    dest_zip = tmp_path / "sample.zip"
    write_archive(source_dir, dest_zip, "zip", conversion_options={"archive_compression_level": "9"})

    assert recorded["kwargs"]["compresslevel"] == 9
    with real_zipfile(dest_zip) as archive:
        assert archive.namelist() == ["hello.txt"]


@pytest.mark.skipif(shutil.which("7z") is None, reason="7z is required for archive conversion")
@pytest.mark.parametrize("output_ext, expected_flag", [("7z", "-mx=9"), ("tar.gz", "-mx=9"), ("tar.xz", "-mx=9"), ("tar.bz2", "-mx=9")])
def test_write_archive_passes_compression_level_to_7z_backed_outputs(
    tmp_path: Path,
    monkeypatch,
    output_ext: str,
    expected_flag: str,
):
    source_dir = tmp_path / "input"
    source_dir.mkdir()
    (source_dir / "hello.txt").write_text("hello", encoding="utf-8")
    dest = tmp_path / f"sample.{output_ext}"

    recorded: list[list[str]] = []

    def fake_run_subprocess(cmd, *, cwd=None, env=None, timeout=600):
        recorded.append(list(cmd))
        dest.write_bytes(b"stub-archive")

        class Result:
            stdout = ""
            stderr = ""

        return Result()

    monkeypatch.setattr(archive_adapter, "run_subprocess", fake_run_subprocess)

    write_archive(source_dir, dest, output_ext, conversion_options={"archive_compression_level": "9"})

    assert expected_flag in recorded[0]


@pytest.mark.skipif(shutil.which("7z") is None, reason="7z is required for archive conversion")
def test_convert_archive_smoke_repackages_zip_to_7z_with_compression_level(tmp_path: Path):
    source_dir = tmp_path / "input"
    source_dir.mkdir()
    (source_dir / "hello.txt").write_text("hello", encoding="utf-8")

    source_zip = tmp_path / "sample.zip"
    with zipfile.ZipFile(source_zip, "w") as archive:
        archive.write(source_dir / "hello.txt", arcname="hello.txt")

    dest_7z = tmp_path / "sample.7z"
    convert_archive(
        source_zip,
        dest_7z,
        output_ext="7z",
        conversion_options={"archive_compression_level": "9"},
    )

    extract_dir = tmp_path / "extract"
    subprocess.run(["7z", "x", "-y", f"-o{extract_dir}", str(dest_7z)], check=True, capture_output=True, text=True)
    assert (extract_dir / "hello.txt").read_text(encoding="utf-8") == "hello"
