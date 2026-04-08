from __future__ import annotations

from pathlib import Path
import shutil
import subprocess

import pytest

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


@pytest.mark.parametrize("output_ext", ["mp3", "opus", "m4a", "adts", "oga"])
def test_build_ffmpeg_command_applies_lossy_audio_options(tmp_path: Path, output_ext: str):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.wav",
        tmp_path / f"demo.{output_ext}",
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


def test_build_ffmpeg_command_applies_flac_conversion_options(tmp_path: Path):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.wav",
        tmp_path / "demo.flac",
        conversion_options={
            "audio_compression_level": "8",
            "audio_sample_rate": "48000",
            "audio_channels": "1",
        },
    )
    assert "-compression_level" in cmd
    assert "8" in cmd
    assert "-ar" in cmd
    assert "48000" in cmd
    assert "-ac" in cmd
    assert "1" in cmd


def test_build_ffmpeg_command_applies_wav_conversion_options(tmp_path: Path):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.wav",
        tmp_path / "demo.wav",
        conversion_options={
            "audio_bitrate": "192k",
            "audio_sample_rate": "22050",
            "audio_channels": "1",
        },
    )
    assert "-b:a" not in cmd
    assert "-ar" in cmd
    assert "22050" in cmd
    assert "-ac" in cmd
    assert "1" in cmd


def test_build_ffmpeg_command_ignores_flac_only_options_for_wav(tmp_path: Path):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.wav",
        tmp_path / "demo.wav",
        conversion_options={
            "audio_compression_level": "8",
            "audio_sample_rate": "22050",
            "audio_channels": "1",
        },
    )
    assert "-compression_level" not in cmd


@pytest.mark.parametrize("output_ext", ["mp4", "webm", "mov", "avi", "mkv", "asf", "flv"])
def test_build_ffmpeg_command_applies_video_options(tmp_path: Path, output_ext: str):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.mov",
        tmp_path / f"demo.{output_ext}",
        conversion_options={
            "video_bitrate": "2M",
            "video_resolution": "720p",
        },
    )
    assert "-b:v" in cmd
    assert "2M" in cmd
    assert "-vf" in cmd
    assert "scale=-2:720" in cmd
    assert cmd[-1] == str(tmp_path / f"demo.{output_ext}")


def test_build_ffmpeg_command_ignores_video_options_for_gif(tmp_path: Path):
    cmd = build_ffmpeg_command(
        tmp_path / "demo.mov",
        tmp_path / "demo.gif",
        conversion_options={
            "video_bitrate": "2M",
            "video_resolution": "720p",
        },
    )
    assert "-b:v" not in cmd
    assert "-vf" not in cmd


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is required for the smoke test")
def test_build_ffmpeg_command_smoke_transcodes_video_with_options(tmp_path: Path):
    source = tmp_path / "source.avi"
    dest = tmp_path / "dest.avi"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "testsrc=size=64x64:rate=1:duration=1",
            "-c:v",
            "mpeg4",
            str(source),
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    cmd = build_ffmpeg_command(
        source,
        dest,
        conversion_options={
            "video_bitrate": "1M",
            "video_resolution": "360p",
        },
    )
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    assert dest.exists()
    assert dest.stat().st_size > 0
