from __future__ import annotations

from pathlib import Path


def build_ffmpeg_command(
    source: Path,
    dest: Path,
    *,
    conversion_options: dict[str, str] | None = None,
) -> list[str]:
    options = conversion_options or {}
    cmd = ["ffmpeg", "-y", "-i", str(source)]
    if dest.suffix.lower() == ".mp3":
        bitrate = options.get("audio_bitrate", "").strip()
        sample_rate = options.get("audio_sample_rate", "").strip()
        channels = options.get("audio_channels", "").strip()
        if bitrate:
            cmd.extend(["-b:a", bitrate])
        if sample_rate:
            cmd.extend(["-ar", sample_rate])
        if channels:
            cmd.extend(["-ac", channels])
    cmd.append(str(dest))
    return cmd
