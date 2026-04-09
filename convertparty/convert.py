from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory

from convertparty.adapters.archive import extract_archive, write_archive
from convertparty.adapters.calibre import build_ebook_convert_command
from convertparty.adapters.common import AdapterError, run_subprocess
from convertparty.adapters.ffmpeg import build_ffmpeg_command
from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.libreoffice import convert_with_soffice
from convertparty.adapters.pandoc import build_pandoc_command
from convertparty.adapters.poppler import build_pdftotext_command, convert_with_pdftocairo
from convertparty.adapters.raw import convert_raw_image
from convertparty.adapters.structured import convert_structured
from convertparty.adapters.tabular import convert_tabular
from convertparty.adapters.tesseract import convert_with_tesseract
from convertparty.registry import RouteRegistry


class Converter:
    def __init__(self, registry: RouteRegistry, env: dict[str, str] | None = None):
        self.registry = registry
        self.env = env

    def convert(
        self,
        source_name: str,
        source_path: Path,
        output_ext: str,
        dest_path: Path,
        *,
        conversion_options: dict[str, str] | None = None,
    ) -> Path:
        route = self.registry.resolve(source_name, output_ext)
        if route is None:
            raise AdapterError(f"unsupported conversion: {source_name} -> {output_ext}")
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        options = conversion_options or {}

        if route.adapter_name == "ffmpeg":
            run_subprocess(build_ffmpeg_command(source_path, dest_path, conversion_options=options), env=self.env)
            return dest_path
        if route.adapter_name == "imagemagick":
            run_subprocess(build_magick_command(source_path, dest_path, conversion_options=options), env=self.env)
            return dest_path
        if route.adapter_name == "pandoc":
            run_subprocess(build_pandoc_command(source_path, dest_path), env=self.env)
            return dest_path
        if route.adapter_name == "archive":
            with TemporaryDirectory(dir=str(dest_path.parent)) as tmpdir:
                extracted_root = Path(tmpdir) / "extracted"
                extract_archive(source_path, extracted_root, env=self.env)
                write_archive(
                    extracted_root,
                    dest_path,
                    route.output_ext,
                    env=self.env,
                    conversion_options=options,
                )
            return dest_path
        if route.adapter_name == "libreoffice":
            convert_with_soffice(source_path, dest_path, output_ext=route.output_ext, env=self.env)
            return dest_path
        if route.adapter_name == "calibre":
            run_subprocess(build_ebook_convert_command(source_path, dest_path), env=self.env, timeout=1800)
            return dest_path
        if route.adapter_name == "poppler":
            run_subprocess(build_pdftotext_command(source_path, dest_path), env=self.env)
            return dest_path
        if route.adapter_name == "pdftocairo":
            return convert_with_pdftocairo(source_path, dest_path, output_ext=route.output_ext, env=self.env)
        if route.adapter_name == "raw":
            convert_raw_image(source_path, dest_path, env=self.env)
            return dest_path
        if route.adapter_name == "tesseract":
            convert_with_tesseract(
                source_path,
                dest_path,
                output_ext=route.output_ext,
                conversion_options=options,
                env=self.env,
            )
            return dest_path
        if route.adapter_name == "structured":
            convert_structured(source_path, dest_path, env=self.env)
            return dest_path
        if route.adapter_name == "duckdb":
            convert_tabular(source_path, dest_path, env=self.env)
            return dest_path

        raise AdapterError(f"adapter not implemented: {route.adapter_name}")
