from __future__ import annotations

from pathlib import Path

from convertparty.adapters.archive import build_7z_command
from convertparty.adapters.common import AdapterError, run_subprocess
from convertparty.adapters.ffmpeg import build_ffmpeg_command
from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.pandoc import build_pandoc_command
from convertparty.registry import RouteRegistry


class Converter:
    def __init__(self, registry: RouteRegistry, env: dict[str, str] | None = None):
        self.registry = registry
        self.env = env

    def convert(self, source_name: str, source_path: Path, output_ext: str, dest_path: Path) -> None:
        route = self.registry.resolve(source_name, output_ext)
        if route is None:
            raise AdapterError(f"unsupported conversion: {source_name} -> {output_ext}")

        if route.adapter_name == "ffmpeg":
            run_subprocess(build_ffmpeg_command(source_path, dest_path), env=self.env)
            return
        if route.adapter_name == "imagemagick":
            run_subprocess(build_magick_command(source_path, dest_path), env=self.env)
            return
        if route.adapter_name == "pandoc":
            run_subprocess(build_pandoc_command(source_path, dest_path), env=self.env)
            return
        if route.adapter_name == "archive":
            run_subprocess(build_7z_command(source_path, dest_path), env=self.env)
            return

        raise AdapterError(f"adapter not implemented: {route.adapter_name}")
