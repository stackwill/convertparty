from __future__ import annotations

from pathlib import Path

from convertparty.adapters.calibre import build_calibre_command
from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.libreoffice import build_soffice_command
from convertparty.adapters.pandoc import build_pandoc_command
from convertparty.adapters.poppler import build_pdftotext_command


def test_build_magick_command(tmp_path: Path):
    cmd = build_magick_command(tmp_path / "demo.webp", tmp_path / "demo.png")
    assert cmd == ["magick", str(tmp_path / "demo.webp"), str(tmp_path / "demo.png")]


def test_build_magick_command_applies_image_quality_for_lossy_output(tmp_path: Path):
    cmd = build_magick_command(
        tmp_path / "demo.png",
        tmp_path / "demo.webp",
        conversion_options={"image_quality": "85"},
    )
    assert cmd == [
        "magick",
        str(tmp_path / "demo.png"),
        "-quality",
        "85",
        str(tmp_path / "demo.webp"),
    ]


def test_build_magick_command_ignores_image_quality_for_non_lossy_output(tmp_path: Path):
    cmd = build_magick_command(
        tmp_path / "demo.png",
        tmp_path / "demo.bmp",
        conversion_options={"image_quality": "85"},
    )
    assert cmd == ["magick", str(tmp_path / "demo.png"), str(tmp_path / "demo.bmp")]


def test_build_pandoc_command(tmp_path: Path):
    cmd = build_pandoc_command(tmp_path / "demo.md", tmp_path / "demo.pdf")
    assert "--pdf-engine=tectonic" in cmd
    assert cmd[-2:] == ["-o", str(tmp_path / "demo.pdf")]


def test_build_soffice_command(tmp_path: Path):
    cmd = build_soffice_command(tmp_path / "demo.docx", tmp_path, "pdf")
    assert cmd[:4] == ["soffice", "--headless", "--convert-to", "pdf"]
    assert cmd[-2:] == [str(tmp_path), str(tmp_path / "demo.docx")]


def test_build_calibre_command(tmp_path: Path):
    cmd = build_calibre_command(tmp_path / "book.epub", tmp_path / "book.azw3")
    assert cmd == ["ebook-convert", str(tmp_path / "book.epub"), str(tmp_path / "book.azw3")]


def test_build_pdftotext_command(tmp_path: Path):
    cmd = build_pdftotext_command(tmp_path / "scan.pdf", tmp_path / "scan.txt")
    assert cmd == ["pdftotext", "-layout", str(tmp_path / "scan.pdf"), str(tmp_path / "scan.txt")]
