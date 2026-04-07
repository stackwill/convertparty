from __future__ import annotations

from pathlib import Path

from convertparty.adapters.ffmpeg import build_ffmpeg_command


def test_build_ffmpeg_command_for_audio_conversion(tmp_path: Path):
    cmd = build_ffmpeg_command(tmp_path / "demo.wav", tmp_path / "demo.mp3")
    assert cmd[:4] == ["ffmpeg", "-y", "-i", str(tmp_path / "demo.wav")]
    assert cmd[-1] == str(tmp_path / "demo.mp3")
