from __future__ import annotations

import convertparty.conversion_options as conversion_options
from convertparty.conversion_options import normalize_submitted_options, schema_for_selection
from convertparty.registry import RouteRegistry


def _field_names(schema: dict[str, object]) -> list[str]:
    return [str(field["name"]) for field in schema["fields"]]


def test_schema_for_selection_exposes_lossy_audio_options_for_audio_routes():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    schema = schema_for_selection(registry, ["demo.wav"], "opus")
    assert schema is not None
    assert _field_names(schema) == ["audio_bitrate", "audio_sample_rate", "audio_channels"]


def test_schema_for_selection_exposes_lossy_audio_options_for_video_to_audio_routes():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    schema = schema_for_selection(registry, ["clip.mp4"], "m4a")
    assert schema is not None
    assert _field_names(schema) == ["audio_bitrate", "audio_sample_rate", "audio_channels"]


def test_schema_for_selection_exposes_flac_specific_options():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    schema = schema_for_selection(registry, ["demo.wav"], "flac")
    assert schema is not None
    assert _field_names(schema) == ["audio_compression_level", "audio_sample_rate", "audio_channels"]


def test_schema_for_selection_exposes_image_quality_for_lossy_image_outputs():
    registry = RouteRegistry.default(available_tools={"magick"})
    schema = schema_for_selection(registry, ["poster.png"], "webp")
    assert schema is not None
    assert _field_names(schema) == ["image_quality"]


def test_schema_for_selection_omits_image_options_for_non_lossy_outputs():
    registry = RouteRegistry.default(available_tools={"magick"})
    assert schema_for_selection(registry, ["poster.png"], "png") is None


def test_normalize_submitted_options_rejects_invalid_flac_compression_level():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    schema = schema_for_selection(registry, ["demo.wav"], "flac")
    values, errors = normalize_submitted_options({"audio_compression_level": "11"}, schema)
    assert values == {}
    assert errors == ["invalid value for compression"]


def test_normalize_submitted_options_accepts_valid_image_quality():
    registry = RouteRegistry.default(available_tools={"magick"})
    schema = schema_for_selection(registry, ["poster.png"], "jpg")
    values, errors = normalize_submitted_options({"image_quality": "85"}, schema)
    assert errors == []
    assert values == {"image_quality": "85"}


def test_schema_for_selection_exposes_video_options_for_curated_outputs():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    schema = schema_for_selection(registry, ["clip.mp4"], "webm")
    assert schema is not None
    assert _field_names(schema) == ["video_bitrate", "video_resolution"]


def test_schema_for_selection_omits_video_options_for_gif_output():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    assert schema_for_selection(registry, ["clip.mp4"], "gif") is None


def test_schema_for_selection_exposes_archive_options_for_compressed_outputs():
    registry = RouteRegistry.default(available_tools={"7z"})
    schema = schema_for_selection(registry, ["sample.zip"], "tar.gz")
    assert schema is not None
    assert _field_names(schema) == ["archive_compression_level"]


def test_schema_for_selection_omits_archive_options_for_plain_tar():
    registry = RouteRegistry.default(available_tools={"7z"})
    assert schema_for_selection(registry, ["sample.zip"], "tar") is None


def test_normalize_submitted_options_rejects_invalid_video_bitrate():
    registry = RouteRegistry.default(available_tools={"ffmpeg"})
    schema = schema_for_selection(registry, ["clip.mp4"], "webm")
    values, errors = normalize_submitted_options({"video_bitrate": "12M"}, schema)
    assert values == {}
    assert errors == ["invalid value for bitrate"]


def test_normalize_submitted_options_accepts_valid_archive_compression_level():
    registry = RouteRegistry.default(available_tools={"7z"})
    schema = schema_for_selection(registry, ["sample.zip"], "7z")
    values, errors = normalize_submitted_options({"archive_compression_level": "5"}, schema)
    assert errors == []
    assert values == {"archive_compression_level": "5"}


def test_schema_for_selection_exposes_ocr_options(monkeypatch):
    monkeypatch.setattr(conversion_options, "list_tesseract_languages", lambda: ("eng", "deu", "osd"))
    registry = RouteRegistry.default(available_tools={"tesseract"})
    schema = schema_for_selection(registry, ["scan.png"], "txt")
    assert schema is not None
    assert _field_names(schema) == ["ocr_language", "ocr_page_segmentation"]


def test_normalize_submitted_options_accepts_valid_ocr_values(monkeypatch):
    monkeypatch.setattr(conversion_options, "list_tesseract_languages", lambda: ("eng", "deu", "osd"))
    registry = RouteRegistry.default(available_tools={"tesseract"})
    schema = schema_for_selection(registry, ["scan.png"], "hocr")
    values, errors = normalize_submitted_options(
        {"ocr_language": "eng", "ocr_page_segmentation": "6"},
        schema,
    )
    assert errors == []
    assert values == {"ocr_language": "eng", "ocr_page_segmentation": "6"}


def test_normalize_submitted_options_rejects_invalid_ocr_language(monkeypatch):
    monkeypatch.setattr(conversion_options, "list_tesseract_languages", lambda: ("eng",))
    registry = RouteRegistry.default(available_tools={"tesseract"})
    schema = schema_for_selection(registry, ["scan.png"], "txt")
    values, errors = normalize_submitted_options({"ocr_language": "fra"}, schema)
    assert values == {}
    assert errors == ["invalid value for language"]
