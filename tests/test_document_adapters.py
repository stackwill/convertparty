from __future__ import annotations

from pathlib import Path
from zipfile import ZipFile

import convertparty.adapters.poppler as poppler_adapter
from convertparty.adapters.calibre import build_calibre_command
from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.libreoffice import build_soffice_command
from convertparty.adapters.pandoc import build_pandoc_command
from convertparty.adapters.poppler import build_pdftocairo_command, build_pdftotext_command
from convertparty.adapters.tesseract import build_tesseract_command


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


def test_build_pdftocairo_command_for_png_uses_singlefile_prefix(tmp_path: Path):
    cmd = build_pdftocairo_command(tmp_path / "scan.pdf", tmp_path / "scan.png", "png")
    assert cmd == [
        "pdftocairo",
        "-png",
        "-f",
        "1",
        "-l",
        "1",
        "-singlefile",
        str(tmp_path / "scan.pdf"),
        str(tmp_path / "scan"),
    ]


def test_build_pdftocairo_command_for_eps_writes_direct_output(tmp_path: Path):
    cmd = build_pdftocairo_command(tmp_path / "scan.pdf", tmp_path / "scan.eps", "eps")
    assert cmd == ["pdftocairo", "-eps", str(tmp_path / "scan.pdf"), str(tmp_path / "scan.eps")]


def test_build_tesseract_command_for_default_text_output(tmp_path: Path):
    cmd = build_tesseract_command(tmp_path / "scan.png", tmp_path / "scan", "txt")
    assert cmd == ["tesseract", str(tmp_path / "scan.png"), str(tmp_path / "scan")]


def test_build_tesseract_command_for_hocr_output(tmp_path: Path):
    cmd = build_tesseract_command(tmp_path / "scan.png", tmp_path / "scan", "hocr")
    assert cmd == ["tesseract", str(tmp_path / "scan.png"), str(tmp_path / "scan"), "hocr"]


def test_build_tesseract_command_applies_language_and_psm(tmp_path: Path):
    cmd = build_tesseract_command(
        tmp_path / "scan.png",
        tmp_path / "scan",
        "tsv",
        conversion_options={"ocr_language": "eng", "ocr_page_segmentation": "6"},
    )
    assert cmd == [
        "tesseract",
        str(tmp_path / "scan.png"),
        str(tmp_path / "scan"),
        "-l",
        "eng",
        "--psm",
        "6",
        "tsv",
    ]


def test_convert_with_pdftocairo_bundles_multi_page_outputs(tmp_path: Path, monkeypatch):
    source = tmp_path / "scan.pdf"
    source.write_bytes(b"%PDF-1.1\n")
    dest = tmp_path / "scan.png"

    monkeypatch.setattr(poppler_adapter, "pdf_page_count", lambda source, env=None: 2)

    def fake_run_subprocess(cmd, *, cwd=None, env=None, timeout=600):
        output_target = Path(cmd[-1])
        if output_target.suffix:
            output_target.write_bytes(b"page")
        else:
            output_target.with_suffix(".png").write_bytes(b"page")

        class Result:
            stdout = ""
            stderr = ""

        return Result()

    monkeypatch.setattr(poppler_adapter, "run_subprocess", fake_run_subprocess)
    bundle_path = poppler_adapter.convert_with_pdftocairo(source, dest, output_ext="png")
    assert bundle_path.name == "scan.zip"
    with ZipFile(bundle_path) as archive:
        assert archive.namelist() == ["page-0001.png", "page-0002.png"]
