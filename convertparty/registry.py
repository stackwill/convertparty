from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import shutil

from convertparty.adapters.common import Route
from convertparty.adapters.raw import detect_raw_tool


AUDIO_INPUTS = (
    "aa",
    "aac",
    "ac3",
    "ac4",
    "adts",
    "aiff",
    "alac",
    "amr",
    "ape",
    "asf",
    "au",
    "aax",
    "caf",
    "dsf",
    "dss",
    "dts",
    "eac3",
    "flac",
    "gsm",
    "m4a",
    "mka",
    "mp2",
    "mp3",
    "oga",
    "ogg",
    "opus",
    "wav",
    "wma",
)
AUDIO_OUTPUTS = ("mp3", "flac", "opus", "m4a", "wav", "adts", "oga")
VIDEO_INPUTS = (
    "3g2",
    "3gp",
    "apng",
    "asf",
    "avi",
    "flv",
    "gif",
    "m2ts",
    "m4v",
    "mkv",
    "mov",
    "mp4",
    "mpeg",
    "mpg",
    "mts",
    "ts",
    "webm",
    "wmv",
)
VIDEO_OUTPUTS = ("mp4", "webm", "mov", "gif", "avi", "mkv", "asf", "flv", "mp3", "flac", "opus", "m4a", "wav")
IMAGE_INPUTS = (
    "avif",
    "bmp",
    "cur",
    "dds",
    "farbfeld",
    "fits",
    "gif",
    "hdr",
    "heic",
    "heif",
    "ico",
    "jfif",
    "jp2",
    "jpeg",
    "jpg",
    "jxl",
    "palm",
    "pcx",
    "pbm",
    "pgm",
    "png",
    "pnm",
    "ppm",
    "psd",
    "qoi",
    "ras",
    "svg",
    "tga",
    "tif",
    "tiff",
    "wbmp",
    "webp",
    "xbm",
    "xpm",
)
IMAGE_OUTPUTS = ("png", "jpg", "webp", "avif", "gif", "tiff", "bmp", "ico", "heic", "heif", "jxl", "jp2", "pdf", "ps", "eps", "svgz")
DOCUMENT_INPUTS = (
    "csv",
    "commonmark",
    "commonmark_x",
    "creole",
    "djot",
    "docbook",
    "docx",
    "dokuwiki",
    "epub",
    "fb2",
    "gfm",
    "htm",
    "html",
    "ipynb",
    "jats",
    "jira",
    "latex",
    "man",
    "markdown",
    "md",
    "mediawiki",
    "muse",
    "odt",
    "org",
    "opml",
    "rst",
    "rtf",
    "tsv",
    "text",
    "tex",
    "textile",
    "tikiwiki",
    "txt",
    "twiki",
    "typst",
    "vimwiki",
)
DOCUMENT_OUTPUTS = (
    "pdf",
    "html",
    "html5",
    "epub",
    "epub3",
    "docx",
    "odt",
    "rtf",
    "txt",
    "plain",
    "md",
    "gfm",
    "commonmark",
    "asciidoc",
    "docbook",
    "fb2",
    "jira",
    "man",
    "mediawiki",
    "org",
    "ipynb",
    "pptx",
    "typst",
    "xwiki",
    "zimwiki",
)
OFFICE_TEXT_INPUTS = ("doc", "docm", "docx", "odt", "rtf")
OFFICE_TEXT_OUTPUTS = ("pdf", "html", "txt", "docx", "odt", "rtf")
OFFICE_SHEET_INPUTS = ("csv", "ods", "xls", "xlsx")
OFFICE_SHEET_OUTPUTS = ("pdf", "html", "csv", "ods", "xlsx")
OFFICE_SLIDE_INPUTS = ("odp", "ppt", "pptx")
OFFICE_SLIDE_OUTPUTS = ("pdf", "html", "odp", "pptx")
EBOOK_INPUTS = (
    "azw",
    "azw3",
    "azw4",
    "cbc",
    "cb7",
    "cbr",
    "cbz",
    "chm",
    "djv",
    "djvu",
    "docx",
    "epub",
    "fb2",
    "fbz",
    "htm",
    "html",
    "htmlz",
    "kepub",
    "lit",
    "lrf",
    "markdown",
    "md",
    "mobi",
    "odt",
    "pdb",
    "pdf",
    "pml",
    "pmlz",
    "rb",
    "rtf",
    "snb",
    "tcr",
    "text",
    "txt",
)
EBOOK_OUTPUTS = ("epub", "azw3", "mobi", "fb2", "pdf")
ARCHIVE_INPUTS = (
    "7z",
    "zip",
    "rar",
    "tar",
    "tar.gz",
    "tar.xz",
    "tar.bz2",
    "tar.zst",
    "gz",
    "xz",
    "bz2",
    "zst",
    "ar",
    "arj",
    "cab",
    "chm",
    "cpio",
    "deb",
    "dmg",
    "iso",
    "msi",
    "pkg",
    "qcow",
    "qcow2",
    "rpm",
    "udf",
    "vdi",
    "vhd",
    "vhdx",
    "wim",
    "xar",
    "z",
)
ARCHIVE_OUTPUTS = ("7z", "zip", "tar", "tar.gz", "tar.xz", "tar.bz2", "tar.zst")
PDF_INPUTS = ("pdf",)
PDF_TEXT_OUTPUTS = ("txt",)
PDF_RENDER_OUTPUTS = ("png", "jpg", "tiff", "svg", "ps", "eps")
RAW_INPUTS = ("arw", "cr2", "cr3", "dng", "nef", "nrw", "orf", "pef", "raf", "rw2", "sr2", "x3f")
RAW_OUTPUTS = ("png", "jpg", "webp", "tiff")
OCR_INPUTS = ("png", "jpg", "jpeg", "tif", "tiff", "bmp", "gif", "webp", "pbm", "pgm", "ppm")
OCR_OUTPUTS = ("txt", "hocr", "tsv")
STRUCTURED_INPUTS = ("json", "yaml", "yml", "xml", "toml")
STRUCTURED_OUTPUTS = ("json", "yaml", "toml")
TABULAR_INPUTS = ("csv", "tsv", "json", "jsonl", "parquet")
TABULAR_OUTPUTS = ("csv", "tsv", "json", "jsonl", "parquet")

COMPOUND_SUFFIXES = {
    "tar.gz": "tar.gz",
    "tar.xz": "tar.xz",
    "tar.bz2": "tar.bz2",
    "tar.zst": "tar.zst",
    "tgz": "tar.gz",
    "txz": "tar.xz",
    "tbz2": "tar.bz2",
    "tbz": "tar.bz2",
    "tzst": "tar.zst",
}
SECTION_PRIORITY = (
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
)
SECTION_LABELS = {
    "audio": "audio",
    "video": "video",
    "image": "image",
    "document": "document",
    "office": "office",
    "ebook": "ebook",
    "archive": "archive",
    "raw": "RAW",
    "ocr": "OCR",
    "structured": "structured",
    "data": "data",
}
OUTPUT_PRIORITY = (
    "pdf",
    "mp4",
    "webm",
    "mp3",
    "flac",
    "opus",
    "m4a",
    "wav",
    "png",
    "jpg",
    "webp",
    "avif",
    "gif",
    "tiff",
    "bmp",
    "ico",
    "html",
    "epub",
    "docx",
    "odt",
    "rtf",
    "txt",
    "json",
    "yaml",
    "toml",
    "md",
    "csv",
    "tsv",
    "jsonl",
    "parquet",
    "7z",
    "zip",
    "tar.gz",
    "tar.xz",
    "tar.bz2",
    "tar.zst",
    "tar",
)


def detect_available_tools() -> set[str]:
    tools: set[str] = set()
    for name in (
        "ffmpeg",
        "magick",
        "pandoc",
        "tectonic",
        "7z",
        "soffice",
        "ebook-convert",
        "pdftotext",
        "pdftocairo",
        "pdfinfo",
        "tesseract",
        "duckdb",
    ):
        if shutil.which(name):
            tools.add(name)
    if shutil.which("jq") and shutil.which("yq") and shutil.which("xq") and shutil.which("tomlq"):
        tools.add("structured")
    if detect_raw_tool():
        tools.add("raw")
    return tools


@dataclass
class RouteRegistry:
    routes: list[Route]

    @classmethod
    def default(cls, available_tools: set[str] | None = None) -> "RouteRegistry":
        tools = detect_available_tools() if available_tools is None else available_tools
        routes: list[Route] = []

        if "ffmpeg" in tools:
            _add_routes(routes, "audio", "ffmpeg", AUDIO_INPUTS, AUDIO_OUTPUTS)
            _add_routes(routes, "video", "ffmpeg", VIDEO_INPUTS, VIDEO_OUTPUTS)
        if "magick" in tools:
            _add_routes(routes, "image", "imagemagick", IMAGE_INPUTS, IMAGE_OUTPUTS)
        if {"pandoc"} <= tools:
            pandoc_outputs = tuple(ext for ext in DOCUMENT_OUTPUTS if ext != "pdf")
            _add_routes(routes, "document", "pandoc", DOCUMENT_INPUTS, pandoc_outputs)
            if "tectonic" in tools:
                _add_routes(routes, "document", "pandoc", DOCUMENT_INPUTS, ("pdf",))
        if "soffice" in tools:
            _add_routes(routes, "office", "libreoffice", OFFICE_TEXT_INPUTS, OFFICE_TEXT_OUTPUTS)
            _add_routes(routes, "office", "libreoffice", OFFICE_SHEET_INPUTS, OFFICE_SHEET_OUTPUTS)
            _add_routes(routes, "office", "libreoffice", OFFICE_SLIDE_INPUTS, OFFICE_SLIDE_OUTPUTS)
        if "ebook-convert" in tools:
            _add_routes(routes, "ebook", "calibre", EBOOK_INPUTS, EBOOK_OUTPUTS)
        if "7z" in tools:
            _add_routes(routes, "archive", "archive", ARCHIVE_INPUTS, ARCHIVE_OUTPUTS)
        if "pdftotext" in tools:
            _add_routes(routes, "document", "poppler", PDF_INPUTS, PDF_TEXT_OUTPUTS)
        if {"pdftocairo", "pdfinfo"} <= tools:
            _add_routes(routes, "document", "pdftocairo", PDF_INPUTS, PDF_RENDER_OUTPUTS)
        if "raw" in tools:
            raw_outputs = RAW_OUTPUTS if "magick" in tools else ("tiff",)
            _add_routes(routes, "raw", "raw", RAW_INPUTS, raw_outputs)
        if "tesseract" in tools:
            _add_routes(routes, "ocr", "tesseract", OCR_INPUTS, OCR_OUTPUTS)
        if "structured" in tools:
            _add_routes(routes, "structured", "structured", STRUCTURED_INPUTS, STRUCTURED_OUTPUTS)
        if "duckdb" in tools:
            _add_routes(routes, "data", "duckdb", TABULAR_INPUTS, TABULAR_OUTPUTS)

        return cls(routes=routes)

    def resolve(self, source_name: str, output_ext: str) -> Route | None:
        source_ext = self.extension_for(source_name)
        target_ext = self.normalize_extension(output_ext)
        for route in self.routes:
            if source_ext in route.input_exts and route.output_ext == target_ext and source_ext != target_ext:
                return route
        return None

    def extension_for(self, source_name: str) -> str:
        lowered = Path(source_name).name.lower().lstrip(".")
        for suffix, canonical in sorted(COMPOUND_SUFFIXES.items(), key=lambda item: len(item[0]), reverse=True):
            if lowered.endswith(f".{suffix}") or lowered == suffix:
                return canonical
        return self.normalize_extension(Path(source_name).suffix.lstrip("."))

    def normalize_extension(self, ext: str) -> str:
        value = ext.lower().lstrip(".")
        return COMPOUND_SUFFIXES.get(value, value)

    def outputs_for_source(self, source_name: str) -> list[str]:
        source_ext = self.extension_for(source_name)
        outputs = {
            route.output_ext
            for route in self.routes
            if source_ext in route.input_exts and route.output_ext != source_ext
        }
        return sorted(outputs, key=self._output_sort_key)

    def shared_outputs(self, source_names: list[str]) -> list[str]:
        if not source_names:
            return []
        shared: set[str] | None = None
        for source_name in source_names:
            outputs = set(self.outputs_for_source(source_name))
            shared = outputs if shared is None else shared & outputs
        if shared is None:
            return []
        return sorted(shared, key=self._output_sort_key)

    def support_matrix(self) -> dict[str, list[str]]:
        matrix: dict[str, set[str]] = defaultdict(set)
        for route in self.routes:
            for ext in route.input_exts:
                if ext != route.output_ext:
                    matrix[ext].add(route.output_ext)
        return {
            ext: sorted(outputs, key=self._output_sort_key)
            for ext, outputs in sorted(matrix.items())
        }

    def support_sections(self) -> list[dict[str, object]]:
        grouped_rows: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        grouped_outputs: dict[str, set[str]] = defaultdict(set)
        route_counts: dict[str, int] = defaultdict(int)
        for route in self.routes:
            route_counts[route.domain] += 1
            grouped_outputs[route.domain].add(route.output_ext)
            for ext in route.input_exts:
                if ext == route.output_ext:
                    continue
                grouped_rows[route.domain][ext].add(route.output_ext)

        sections: list[dict[str, object]] = []
        for domain in self._ordered_domains(grouped_rows):
            entries = [
                {
                    "input": ext,
                    "outputs": sorted(outputs, key=self._output_sort_key),
                }
                for ext, outputs in sorted(grouped_rows[domain].items())
            ]
            sections.append(
                {
                    "domain": domain,
                    "label": SECTION_LABELS.get(domain, domain),
                    "input_count": len(entries),
                    "output_count": len(grouped_outputs[domain]),
                    "route_count": route_counts[domain],
                    "entries": entries,
                }
            )
        return sections

    def support_stats(self) -> dict[str, int]:
        input_formats: set[str] = set()
        output_formats: set[str] = set()
        total_routes = 0
        for route in self.routes:
            output_formats.add(route.output_ext)
            for ext in route.input_exts:
                if ext == route.output_ext:
                    continue
                input_formats.add(ext)
                total_routes += 1
        return {
            "total_formats": len(input_formats | output_formats),
            "input_formats": len(input_formats),
            "output_formats": len(output_formats),
            "route_count": total_routes,
        }

    def support_overview(self) -> list[dict[str, object]]:
        grouped_inputs: dict[str, set[str]] = defaultdict(set)
        grouped_outputs: dict[str, set[str]] = defaultdict(set)
        for route in self.routes:
            grouped_inputs[route.domain].update(route.input_exts)
            grouped_outputs[route.domain].add(route.output_ext)
        return [
            {
                "domain": domain,
                "inputs": sorted(grouped_inputs[domain]),
                "outputs": sorted(grouped_outputs[domain], key=self._output_sort_key),
            }
            for domain in self._ordered_domains(grouped_outputs)
        ]

    def _output_sort_key(self, ext: str) -> tuple[int, str]:
        try:
            return (OUTPUT_PRIORITY.index(ext), ext)
        except ValueError:
            return (len(OUTPUT_PRIORITY), ext)

    def _ordered_domains(self, values_by_domain: dict[str, object]) -> list[str]:
        return sorted(
            values_by_domain,
            key=lambda domain: (
                SECTION_PRIORITY.index(domain) if domain in SECTION_PRIORITY else len(SECTION_PRIORITY),
                domain,
            ),
        )


def _add_routes(
    routes: list[Route],
    domain: str,
    adapter_name: str,
    input_exts: tuple[str, ...],
    output_exts: tuple[str, ...],
) -> None:
    routes.extend(Route(domain, adapter_name, input_exts, output_ext) for output_ext in output_exts)
