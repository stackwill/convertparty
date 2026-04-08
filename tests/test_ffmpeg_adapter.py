from __future__ import annotations

from pathlib import Path

from convertparty.adapters.ffmpeg import build_ffmpeg_command


def test_build_ffmpeg_command_for_audio_conversion(tmp_path: Path):
    cmd = build_ffmpeg_command(tmp_path / "demo.wav", tmp_path / "demo.mp3")
    assert cmd[:4] == ["ffmpeg", "-y", "-i", str(tmp_path / "demo.wav")]
    assert cmd[-1] == str(tmp_path / "demo.mp3")


def test_build_ffmpeg_command_applies_mp3_conversion_options(tmp_path: Path):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.wav",
        tmp_path / "demo.mp3",
        conversion_options={
            "audio_bitrate": "192k",
            "audio_sample_rate": "44100",
            "audio_channels": "2",
        },
    )
    assert "-b:a" in cmd
    assert "192k" in cmd
    assert "-ar" in cmd
    assert "44100" in cmd
    assert "-ac" in cmd
    assert "2" in cmd
