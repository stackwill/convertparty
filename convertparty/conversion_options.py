from __future__ import annotations

from copy import deepcopy
from typing import Mapping

from convertparty.adapters.common import Route


MP3_AUDIO_FIELDS = (
    {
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
    },
    {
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
    },
    {
        "name": "audio_channels",
        "label": "channels",
        "type": "select",
        "choices": (
            {"value": "", "label": "default"},
            {"value": "1", "label": "mono"},
            {"value": "2", "label": "stereo"},
        ),
    },
)


def _schema_for_route(route: Route) -> dict[str, object] | None:
    if route.adapter_name == "ffmpeg" and route.domain == "audio" and route.output_ext == "mp3":
        return {
            "schema_id": "ffmpeg-audio-mp3",
            "summary": "conversion options",
            "description": "Optional encoder settings. Leave every field on default to keep the current behavior.",
            "fields": deepcopy(list(MP3_AUDIO_FIELDS)),
        }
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
