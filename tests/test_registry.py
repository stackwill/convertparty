from __future__ import annotations

from convertparty.registry import RouteRegistry


def test_registry_resolves_audio_route_to_ffmpeg():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    route = registry.resolve("demo.mp3", "flac")
    assert route is not None
    assert route.adapter_name == "ffmpeg"
    assert route.domain == "audio"


def test_registry_rejects_unknown_pair():
    registry = RouteRegistry.default(available_tools={"ffmpeg", "magick", "pandoc", "tectonic", "7z"})
    assert registry.resolve("demo.xyz", "pdf") is None


def test_registry_lists_shared_outputs_for_same_domain_batch():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    outputs = registry.shared_outputs(["demo.wav", "voice.m4a"])
    assert outputs[:3] == ["mp3", "flac", "opus"]


def test_registry_rejects_impossible_mixed_batch_output():
    registry = RouteRegistry.default(available_tools={"ffmpeg", "magick"})
    assert registry.shared_outputs(["demo.wav", "sheet.png"]) == []


def test_registry_normalizes_compound_archive_extensions():
    registry = RouteRegistry.default(available_tools={"7z"})
    assert registry.extension_for("sample.tgz") == "tar.gz"
    assert registry.extension_for("sample.tbz2") == "tar.bz2"
    route = registry.resolve("sample.tgz", "zip")
    assert route is not None
    assert route.adapter_name == "archive"


def test_registry_exposes_calibre_and_poppler_routes_when_available():
    registry = RouteRegistry.default(available_tools={"ebook-convert", "pdftotext", "pdftocairo", "pdfinfo"})
    assert registry.resolve("book.azw3", "epub") is not None
    pdf_to_txt = registry.resolve("scan.pdf", "txt")
    assert pdf_to_txt is not None
    assert pdf_to_txt.adapter_name == "poppler"
    pdf_to_png = registry.resolve("scan.pdf", "png")
    assert pdf_to_png is not None
    assert pdf_to_png.adapter_name == "pdftocairo"


def test_registry_limits_pandoc_pdf_without_tectonic():
    registry = RouteRegistry.default(available_tools={"pandoc"})
    assert registry.resolve("notes.md", "pdf") is None


def test_registry_exposes_expanded_ffmpeg_routes():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    assert registry.resolve("voice.aax", "mp3") is not None
    assert registry.resolve("clip.gif", "mkv") is not None
    assert registry.resolve("clip.mp4", "gif") is not None


def test_registry_exposes_expanded_imagemagick_routes():
    registry = RouteRegistry.default(available_tools={"magick"})
    assert registry.resolve("scan.pcx", "png") is not None
    assert registry.resolve("poster.png", "pdf") is not None
    assert registry.resolve("art.fits", "svgz") is not None


def test_registry_exposes_expanded_pandoc_routes():
    registry = RouteRegistry.default(available_tools={"pandoc"})
    assert registry.resolve("table.csv", "gfm") is not None
    assert registry.resolve("notes.opml", "html5") is not None
    assert registry.resolve("notes.tsv", "zimwiki") is not None


def test_registry_exposes_structured_and_tabular_routes():
    registry = RouteRegistry.default(available_tools={"structured", "duckdb"})
    assert registry.resolve("settings.json", "yaml") is not None
    assert registry.resolve("config.xml", "toml") is not None
    assert registry.resolve("rows.csv", "parquet") is not None
    assert registry.resolve("rows.jsonl", "tsv") is not None


def test_registry_exposes_tesseract_and_expanded_archive_inputs():
    registry = RouteRegistry.default(available_tools={"tesseract", "7z"})
    ocr_route = registry.resolve("scan.png", "hocr")
    assert ocr_route is not None
    assert ocr_route.adapter_name == "tesseract"
    archive_route = registry.resolve("disk.iso", "zip")
    assert archive_route is not None
    assert archive_route.adapter_name == "archive"


def test_registry_support_sections_are_ordered_and_exhaustive():
    registry = RouteRegistry.default(
        available_tools={
            "ffmpeg",
            "magick",
            "pandoc",
            "tectonic",
            "soffice",
            "ebook-convert",
            "7z",
            "pdftotext",
            "pdftocairo",
            "pdfinfo",
            "raw",
            "tesseract",
            "structured",
            "duckdb",
        }
    )

    sections = registry.support_sections()
    assert [section["domain"] for section in sections] == [
        "audio",
        "video",
        "image",
        "document",
        "office",
        "ebook",
        "archive",
        "raw",
        "ocr",
        "structured",
        "data",
    ]

    flattened = {
        (entry["input"], output)
        for section in sections
        for entry in section["entries"]
        for output in entry["outputs"]
    }
    matrix_pairs = {
        (input_ext, output)
        for input_ext, outputs in registry.support_matrix().items()
        for output in outputs
    }
    assert flattened == matrix_pairs

    raw_section = next(section for section in sections if section["domain"] == "raw")
    assert any(entry["input"] == "nef" for entry in raw_section["entries"])
