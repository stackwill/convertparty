from __future__ import annotations

from pathlib import Path
import shutil
import tarfile
import zipfile

import pytest

from convertparty.adapters.archive import _is_safe_member_path, convert_archive


def test_is_safe_member_path_rejects_traversal():
    assert _is_safe_member_path("folder/file.txt")
    assert not _is_safe_member_path("../escape.txt")
    assert not _is_safe_member_path("/absolute/file.txt")
    assert not _is_safe_member_path(r"C:\escape.txt")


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
