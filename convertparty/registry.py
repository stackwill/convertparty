from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from convertparty.adapters.common import Route


AUDIO_INPUTS = (
    "aac",
    "ac3",
    "aiff",
    "alac",
    "amr",
    "au",
    "caf",
    "flac",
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
AUDIO_OUTPUTS = ("mp3", "flac", "opus", "m4a", "wav")
VIDEO_INPUTS = (
    "avi",
    "flv",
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
VIDEO_OUTPUTS = ("mp4", "mp3", "flac", "opus", "m4a", "wav")
IMAGE_INPUTS = (
    "avif",
    "bmp",
    "gif",
    "heic",
    "heif",
    "ico",
    "jfif",
    "jp2",
    "jpeg",
    "jpg",
    "jxl",
    "pbm",
    "pgm",
    "png",
    "pnm",
    "ppm",
    "psd",
    "qoi",
    "svg",
    "tga",
    "tif",
    "tiff",
    "webp",
    "xbm",
    "xpm",
)
IMAGE_OUTPUTS = ("png", "jpg", "webp", "avif", "gif", "tiff", "bmp", "ico")
DOCUMENT_INPUTS = (
    "docx",
    "epub",
    "htm",
    "html",
    "markdown",
    "md",
    "odt",
    "org",
    "rst",
    "rtf",
    "text",
    "tex",
    "txt",
)
DOCUMENT_OUTPUTS = ("pdf", "html", "epub", "docx", "odt", "rtf", "txt", "md")
ARCHIVE_INPUTS = ("7z", "tar", "zip")
ARCHIVE_OUTPUTS: tuple[str, ...] = ()
OUTPUT_PRIORITY = ("pdf", "mp4", "mp3", "flac", "opus", "m4a", "wav", "png", "jpg", "webp", "avif", "gif", "tiff", "bmp", "ico", "html", "epub", "docx", "odt", "rtf", "txt", "md", "7z")


@dataclass
class RouteRegistry:
    routes: list[Route]

    @classmethod
    def default(cls) -> "RouteRegistry":
        routes: list[Route] = []
        routes.extend(Route("audio", "ffmpeg", AUDIO_INPUTS, output_ext) for output_ext in AUDIO_OUTPUTS)
        routes.extend(Route("video", "ffmpeg", VIDEO_INPUTS, output_ext) for output_ext in VIDEO_OUTPUTS)
        routes.extend(Route("image", "imagemagick", IMAGE_INPUTS, output_ext) for output_ext in IMAGE_OUTPUTS)
        routes.extend(Route("document", "pandoc", DOCUMENT_INPUTS, output_ext) for output_ext in DOCUMENT_OUTPUTS)
        routes.extend(Route("archive", "archive", ARCHIVE_INPUTS, output_ext) for output_ext in ARCHIVE_OUTPUTS)
        return cls(
            routes=routes
        )

    def resolve(self, source_name: str, output_ext: str) -> Route | None:
        source_ext = self.extension_for(source_name)
        target_ext = output_ext.lower().lstrip(".")
        for route in self.routes:
            if source_ext in route.input_exts and route.output_ext == target_ext and source_ext != target_ext:
                return route
        return None

    def extension_for(self, source_name: str) -> str:
        return Path(source_name).suffix.lstrip(".").lower()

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

    def support_overview(self) -> list[dict[str, object]]:
        groups = [
            ("audio", AUDIO_INPUTS, AUDIO_OUTPUTS),
            ("video", VIDEO_INPUTS, VIDEO_OUTPUTS),
            ("image", IMAGE_INPUTS, IMAGE_OUTPUTS),
            ("document", DOCUMENT_INPUTS, DOCUMENT_OUTPUTS),
            ("archive", ARCHIVE_INPUTS, ARCHIVE_OUTPUTS),
        ]
        return [
            {
                "domain": domain,
                "inputs": list(inputs),
                "outputs": list(outputs),
            }
            for domain, inputs, outputs in groups
            if outputs
        ]

    def _output_sort_key(self, ext: str) -> tuple[int, str]:
        try:
            return (OUTPUT_PRIORITY.index(ext), ext)
        except ValueError:
            return (len(OUTPUT_PRIORITY), ext)
