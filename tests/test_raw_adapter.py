from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from convertparty.adapters.common import AdapterError
from convertparty.adapters.raw import build_dcraw_command, convert_raw_image, detect_raw_tool


def test_detect_raw_tool_prefers_dcraw_emu(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(
        "convertparty.adapters.raw.shutil.which",
        lambda name: f"/usr/bin/{name}" if name in {"dcraw", "dcraw_emu"} else None,
    )
    assert detect_raw_tool() == "/usr/bin/dcraw_emu"


def test_detect_raw_tool_falls_back_to_dcraw(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("convertparty.adapters.raw.shutil.which", lambda name: "/usr/bin/dcraw" if name == "dcraw" else None)
    assert detect_raw_tool() == "/usr/bin/dcraw"


def test_build_dcraw_command_uses_detected_tool(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr("convertparty.adapters.raw.detect_raw_tool", lambda: "/opt/bin/dcraw_emu")
    assert build_dcraw_command(tmp_path / "photo.nef") == ["dcraw_emu", "-T", "-Z", "-", str(tmp_path / "photo.nef")]


def test_build_dcraw_command_uses_legacy_dcraw_flags(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setattr("convertparty.adapters.raw.detect_raw_tool", lambda: "/opt/bin/dcraw")
    assert build_dcraw_command(tmp_path / "photo.nef") == ["dcraw", "-T", "-c", str(tmp_path / "photo.nef")]


def test_convert_raw_image_writes_tiff_directly(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    source = tmp_path / "photo.nef"
    dest = tmp_path / "photo.tiff"
    source.write_bytes(b"raw")
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs):
        calls.append(cmd)
        stdout = kwargs["stdout"]
        stdout.write(b"tiff")
        return subprocess.CompletedProcess(cmd, 0, stderr=b"")

    monkeypatch.setattr("convertparty.adapters.raw.detect_raw_tool", lambda: "/usr/bin/dcraw")
    monkeypatch.setattr("convertparty.adapters.raw.subprocess.run", fake_run)

    convert_raw_image(source, dest)

    assert calls == [["dcraw", "-T", "-c", str(source)]]
    assert dest.read_bytes() == b"tiff"


def test_convert_raw_image_uses_magick_for_non_tiff_outputs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    source = tmp_path / "photo.nef"
    dest = tmp_path / "photo.png"
    source.write_bytes(b"raw")
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **kwargs):
        calls.append(cmd)
        if cmd[0] in {"dcraw", "dcraw_emu"}:
            kwargs["stdout"].write(b"tiff")
            return subprocess.CompletedProcess(cmd, 0, stderr=b"")
        Path(cmd[-1]).write_bytes(b"png")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr("convertparty.adapters.raw.detect_raw_tool", lambda: "/usr/bin/dcraw")
    monkeypatch.setattr("convertparty.adapters.raw.shutil.which", lambda name: "/usr/bin/magick" if name == "magick" else None)
    monkeypatch.setattr("convertparty.adapters.raw.subprocess.run", fake_run)

    convert_raw_image(source, dest)

    assert calls[0] == ["dcraw", "-T", "-c", str(source)]
    assert calls[1][0] == "magick"
    assert calls[1][-1] == str(dest)
    assert dest.read_bytes() == b"png"


def test_convert_raw_image_requires_magick_for_non_tiff(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    source = tmp_path / "photo.nef"
    dest = tmp_path / "photo.png"
    source.write_bytes(b"raw")

    monkeypatch.setattr("convertparty.adapters.raw.detect_raw_tool", lambda: "/usr/bin/dcraw")
    monkeypatch.setattr("convertparty.adapters.raw.shutil.which", lambda _name: None)

    with pytest.raises(AdapterError, match="requires ImageMagick"):
        convert_raw_image(source, dest)
