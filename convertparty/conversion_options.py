from __future__ import annotations

from copy import deepcopy
from typing import Mapping

from convertparty.adapters.common import Route
from convertparty.adapters.tesseract import list_tesseract_languages


AUDIO_BITRATE_FIELD = {
    "name": "audio_bitrate",
    "label": "bitrate",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "128k", "label": "128 kbps"},
        {"value": "160k", "label": "160 kbps"},
        {"value": "192k", "label": "192 kbps"},
        {"value": "256k", "label": "256 kbps"},
        {"value": "320k", "label": "320 kbps"},
    ),
}
AUDIO_SAMPLE_RATE_FIELD = {
    "name": "audio_sample_rate",
    "label": "sample rate",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "22050", "label": "22.05 kHz"},
        {"value": "32000", "label": "32 kHz"},
        {"value": "44100", "label": "44.1 kHz"},
        {"value": "48000", "label": "48 kHz"},
    ),
}
AUDIO_CHANNELS_FIELD = {
    "name": "audio_channels",
    "label": "channels",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "1", "label": "mono"},
        {"value": "2", "label": "stereo"},
    ),
}
FLAC_COMPRESSION_LEVEL_FIELD = {
    "name": "audio_compression_level",
    "label": "compression",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "0", "label": "fastest"},
        {"value": "5", "label": "balanced"},
        {"value": "8", "label": "smallest"},
    ),
}
IMAGE_QUALITY_FIELD = {
    "name": "image_quality",
    "label": "quality",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "60", "label": "60"},
        {"value": "75", "label": "75"},
        {"value": "85", "label": "85"},
        {"value": "92", "label": "92"},
    ),
}
VIDEO_BITRATE_FIELD = {
    "name": "video_bitrate",
    "label": "bitrate",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "500k", "label": "500 kbps"},
        {"value": "1M", "label": "1 Mbps"},
        {"value": "2M", "label": "2 Mbps"},
        {"value": "4M", "label": "4 Mbps"},
        {"value": "8M", "label": "8 Mbps"},
    ),
}
VIDEO_RESOLUTION_FIELD = {
    "name": "video_resolution",
    "label": "resolution",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "360p", "label": "360p"},
        {"value": "480p", "label": "480p"},
        {"value": "720p", "label": "720p"},
        {"value": "1080p", "label": "1080p"},
    ),
}
ARCHIVE_COMPRESSION_LEVEL_FIELD = {
    "name": "archive_compression_level",
    "label": "compression",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "0", "label": "store only"},
        {"value": "1", "label": "fastest"},
        {"value": "5", "label": "balanced"},
        {"value": "9", "label": "smallest"},
    ),
}
OCR_LANGUAGE_FIELD_BASE = {
    "name": "ocr_language",
    "label": "language",
    "type": "select",
}
OCR_PSM_FIELD = {
    "name": "ocr_page_segmentation",
    "label": "page segmentation",
    "type": "select",
    "choices": (
        {"value": "", "label": "default"},
        {"value": "3", "label": "automatic"},
        {"value": "4", "label": "single column"},
        {"value": "6", "label": "single block"},
        {"value": "7", "label": "single line"},
        {"value": "8", "label": "single word"},
        {"value": "11", "label": "sparse text"},
        {"value": "12", "label": "sparse text + OSD"},
        {"value": "13", "label": "raw line"},
    ),
}

LOSSY_AUDIO_FIELDS = (
    AUDIO_BITRATE_FIELD,
    AUDIO_SAMPLE_RATE_FIELD,
    AUDIO_CHANNELS_FIELD,
)
PCM_AUDIO_FIELDS = (
    AUDIO_SAMPLE_RATE_FIELD,
    AUDIO_CHANNELS_FIELD,
)
FLAC_AUDIO_FIELDS = (
    FLAC_COMPRESSION_LEVEL_FIELD,
    AUDIO_SAMPLE_RATE_FIELD,
    AUDIO_CHANNELS_FIELD,
)
VIDEO_FIELDS = (
    VIDEO_BITRATE_FIELD,
    VIDEO_RESOLUTION_FIELD,
)
ARCHIVE_FIELDS = (ARCHIVE_COMPRESSION_LEVEL_FIELD,)
LOSSY_AUDIO_OUTPUTS = {"mp3", "opus", "m4a", "adts", "oga"}
PCM_AUDIO_OUTPUTS = {"wav"}
LOSSLESS_AUDIO_OUTPUTS = {"flac"}
LOSSY_IMAGE_OUTPUTS = {"jpg", "webp", "avif", "heic", "heif", "jxl", "jp2"}
CURATED_VIDEO_OUTPUTS = {"mp4", "webm", "mov", "avi", "mkv", "asf", "flv"}
COMPRESSED_ARCHIVE_OUTPUTS = {"zip", "7z", "tar.gz", "tar.xz", "tar.bz2"}
OCR_OUTPUTS = {"txt", "hocr", "tsv"}


def _build_schema(
    schema_id: str,
    description: str,
    fields: tuple[dict[str, object], ...],
) -> dict[str, object]:
    return {
        "schema_id": schema_id,
        "summary": "conversion options",
        "description": description,
        "fields": deepcopy(list(fields)),
    }


def _audio_schema_for_output(output_ext: str) -> dict[str, object] | None:
    if output_ext in LOSSY_AUDIO_OUTPUTS:
        return _build_schema(
            f"ffmpeg-audio-{output_ext}",
            "Optional encoder settings. Leave every field on default to keep the current behavior.",
            LOSSY_AUDIO_FIELDS,
        )
    if output_ext in PCM_AUDIO_OUTPUTS:
        return _build_schema(
            "ffmpeg-audio-pcm",
            "Optional output settings for PCM audio. Leave every field on default to keep the current behavior.",
            PCM_AUDIO_FIELDS,
        )
    if output_ext in LOSSLESS_AUDIO_OUTPUTS:
        return _build_schema(
            "ffmpeg-audio-flac",
            "Optional encoder settings. Leave every field on default to keep the current behavior.",
            FLAC_AUDIO_FIELDS,
        )
    return None


def _image_schema_for_output(output_ext: str) -> dict[str, object] | None:
    if output_ext not in LOSSY_IMAGE_OUTPUTS:
        return None
    return _build_schema(
        f"imagemagick-image-{output_ext}",
        "Optional encoder quality setting for lossy image outputs. Leave on default to keep the current behavior.",
        (IMAGE_QUALITY_FIELD,),
    )


def _video_schema_for_output(output_ext: str) -> dict[str, object] | None:
    if output_ext not in CURATED_VIDEO_OUTPUTS:
        return None
    return _build_schema(
        f"ffmpeg-video-{output_ext}",
        "Optional output settings for video container formats. Leave every field on default to keep the current behavior.",
        VIDEO_FIELDS,
    )


def _archive_schema_for_output(output_ext: str) -> dict[str, object] | None:
    if output_ext not in COMPRESSED_ARCHIVE_OUTPUTS:
        return None
    return _build_schema(
        f"archive-{output_ext}",
        "Optional compression level for compressed archive outputs. Leave on default to keep the current behavior.",
        ARCHIVE_FIELDS,
    )


def _ocr_language_field() -> dict[str, object]:
    languages = list_tesseract_languages()
    preferred = [code for code in ("eng", "osd", "deu", "fra", "spa") if code in languages]
    remaining = [code for code in languages if code not in preferred]
    choices = [{"value": "", "label": "default"}]
    choices.extend({"value": code, "label": code} for code in preferred + remaining)
    field = deepcopy(OCR_LANGUAGE_FIELD_BASE)
    field["choices"] = tuple(choices)
    return field


def _ocr_schema_for_output(output_ext: str) -> dict[str, object] | None:
    if output_ext not in OCR_OUTPUTS:
        return None
    return _build_schema(
        f"tesseract-{output_ext}",
        "Optional OCR settings. Leave on default to keep the current language and page analysis behavior.",
        (_ocr_language_field(), OCR_PSM_FIELD),
    )

def _schema_for_route(route: Route) -> dict[str, object] | None:
    if route.adapter_name == "ffmpeg":
        audio_schema = _audio_schema_for_output(route.output_ext)
        if audio_schema is not None:
            return audio_schema
        return _video_schema_for_output(route.output_ext)
    if route.adapter_name == "imagemagick":
        return _image_schema_for_output(route.output_ext)
    if route.adapter_name == "archive":
        return _archive_schema_for_output(route.output_ext)
    if route.adapter_name == "tesseract":
        return _ocr_schema_for_output(route.output_ext)
    return None


def build_option_matrix(registry) -> dict[str, dict[str, dict[str, object]]]:
    matrix: dict[str, dict[str, dict[str, object]]] = {}
    for route in registry.routes:
        schema = _schema_for_route(route)
        if schema is None:
            continue
        for input_ext in route.input_exts:
            if input_ext == route.output_ext:
                continue
            matrix.setdefault(input_ext, {})[route.output_ext] = deepcopy(schema)
    return matrix


def schema_for_selection(registry, source_names: list[str], output_format: str) -> dict[str, object] | None:
    if not source_names or not output_format:
        return None
    matrix = build_option_matrix(registry)
    schemas: list[dict[str, object]] = []
    for source_name in source_names:
        source_ext = registry.extension_for(source_name)
        schema = matrix.get(source_ext, {}).get(output_format)
        if schema is None:
            return None
        schemas.append(schema)
    first = schemas[0]
    if any(schema.get("schema_id") != first.get("schema_id") for schema in schemas[1:]):
        return None
    return deepcopy(first)


def normalize_submitted_options(
    form: Mapping[str, str],
    schema: dict[str, object] | None,
) -> tuple[dict[str, str], list[str]]:
    if schema is None:
        return {}, []
    fields = schema.get("fields", [])
    values: dict[str, str] = {}
    errors: list[str] = []
    for field in fields:
        name = str(field["name"])
        raw_value = str(form.get(name, "")).strip()
        if not raw_value:
            continue
        if field.get("type") == "select":
            allowed = {str(choice["value"]) for choice in field.get("choices", []) if str(choice["value"])}
            if raw_value not in allowed:
                errors.append(f"invalid value for {field['label']}")
                continue
        values[name] = raw_value
    return values, errors
