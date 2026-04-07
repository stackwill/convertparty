from __future__ import annotations

from convertparty.registry import RouteRegistry


def test_registry_resolves_audio_route_to_ffmpeg():
    registry = RouteRegistry.default()
    route = registry.resolve("demo.mp3", "flac")
    assert route is not None
    assert route.adapter_name == "ffmpeg"
    assert route.domain == "audio"


def test_registry_rejects_unknown_pair():
    registry = RouteRegistry.default()
    assert registry.resolve("demo.xyz", "pdf") is None


def test_registry_lists_shared_outputs_for_same_domain_batch():
    registry = RouteRegistry.default()
    outputs = registry.shared_outputs(["demo.wav", "voice.m4a"])
    assert outputs[:3] == ["mp3", "flac", "opus"]


def test_registry_rejects_impossible_mixed_batch_output():
    registry = RouteRegistry.default()
    assert registry.shared_outputs(["demo.wav", "sheet.png"]) == []
