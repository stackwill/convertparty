from __future__ import annotations

from pathlib import Path

from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.libreoffice import build_soffice_command
from convertparty.adapters.pandoc import build_pandoc_command


def test_build_magick_command(tmp_path: Path):
    cmd = build_magick_command(tmp_path / "demo.webp", tmp_path / "demo.png")
    assert cmd == ["magick", str(tmp_path / "demo.webp"), str(tmp_path / "demo.png")]


def test_build_pandoc_command(tmp_path: Path):
    cmd = build_pandoc_command(tmp_path / "demo.md", tmp_path / "demo.pdf")
    assert "--pdf-engine=tectonic" in cmd
    assert cmd[-2:] == ["-o", str(tmp_path / "demo.pdf")]


def test_build_soffice_command(tmp_path: Path):
    cmd = build_soffice_command(tmp_path / "demo.docx", tmp_path)
    assert "--convert-to" in cmd
