from __future__ import annotations

from pathlib import Path


LOSSY_AUDIO_OUTPUTS = {"mp3", "opus", "m4a", "adts", "oga"}
LOSSLESS_AUDIO_OUTPUTS = {"flac"}
PCM_AUDIO_OUTPUTS = {"wav"}
VIDEO_OUTPUTS = {"mp4", "webm", "mov", "avi", "mkv", "asf", "flv"}

VIDEO_BITRATE_OPTIONS = {
    "500k": "500k",
    "1M": "1M",
    "2M": "2M",
    "4M": "4M",
    "8M": "8M",
}
VIDEO_RESOLUTION_OPTIONS = {
    "360p": "scale=-2:360",
    "480p": "scale=-2:480",
    "720p": "scale=-2:720",
    "1080p": "scale=-2:1080",
}


def build_ffmpeg_command(
    source: Path,
    dest: Path,
    *,
    conversion_options: dict[str, str] | None = None,
) -> list[str]:
    options = conversion_options or {}
    cmd = ["ffmpeg", "-y", "-i", str(source)]
    output_ext = dest.suffix.lower().lstrip(".")
    if output_ext in LOSSY_AUDIO_OUTPUTS:
        bitrate = options.get("audio_bitrate", "").strip()
        if bitrate:
            cmd.extend(["-b:a", bitrate])
        sample_rate = options.get("audio_sample_rate", "").strip()
        if sample_rate:
            cmd.extend(["-ar", sample_rate])
        channels = options.get("audio_channels", "").strip()
        if channels:
            cmd.extend(["-ac", channels])
    elif output_ext in LOSSLESS_AUDIO_OUTPUTS:
        compression_level = options.get("audio_compression_level", "").strip()
        if compression_level:
            cmd.extend(["-compression_level", compression_level])
        sample_rate = options.get("audio_sample_rate", "").strip()
        if sample_rate:
            cmd.extend(["-ar", sample_rate])
        channels = options.get("audio_channels", "").strip()
        if channels:
            cmd.extend(["-ac", channels])
    elif output_ext in PCM_AUDIO_OUTPUTS:
        sample_rate = options.get("audio_sample_rate", "").strip()
        if sample_rate:
            cmd.extend(["-ar", sample_rate])
        channels = options.get("audio_channels", "").strip()
        if channels:
            cmd.extend(["-ac", channels])
    elif output_ext in VIDEO_OUTPUTS:
        bitrate = options.get("video_bitrate", "").strip()
        if bitrate:
            cmd.extend(["-b:v", VIDEO_BITRATE_OPTIONS.get(bitrate, bitrate)])
        resolution = options.get("video_resolution", "").strip()
        if resolution:
            scale = VIDEO_RESOLUTION_OPTIONS.get(resolution, resolution)
            cmd.extend(["-vf", scale])
    cmd.append(str(dest))
    return cmd
