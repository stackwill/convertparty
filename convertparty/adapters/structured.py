from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

from convertparty.adapters.common import AdapterError, run_subprocess


def convert_structured(source: Path, dest: Path, *, env: dict[str, str] | None = None) -> None:
    source_ext = _normalize_structured_ext(source.suffix)
    dest_ext = _normalize_structured_ext(dest.suffix)
    if dest_ext not in {"json", "yaml", "toml"}:
        raise AdapterError(f"unsupported structured output: {dest_ext}")

    with TemporaryDirectory(dir=str(dest.parent)) as tmpdir:
        json_path = Path(tmpdir) / "payload.json"
        if source_ext == "json":
            shutil.copyfile(source, json_path)
        elif source_ext == "yaml":
            result = run_subprocess(["yq", ".", str(source)], env=env)
            json_path.write_text(result.stdout, encoding="utf-8")
        elif source_ext == "xml":
            result = run_subprocess(["xq", ".", str(source)], env=env)
            json_path.write_text(result.stdout, encoding="utf-8")
        elif source_ext == "toml":
            result = run_subprocess(["tomlq", ".", str(source)], env=env)
            json_path.write_text(result.stdout, encoding="utf-8")
        else:
            raise AdapterError(f"unsupported structured input: {source_ext}")

        if dest_ext == "json":
            shutil.copyfile(json_path, dest)
            return
        if dest_ext == "yaml":
            result = run_subprocess(
                ["yq", "-y", "-n", "--slurpfile", "doc", str(json_path), "$doc[0]"],
                env=env,
            )
            dest.write_text(result.stdout, encoding="utf-8")
            return
        if dest_ext == "toml":
            result = run_subprocess(
                ["tomlq", "-t", "-n", "--slurpfile", "doc", str(json_path), "$doc[0]"],
                env=env,
            )
            dest.write_text(result.stdout, encoding="utf-8")
            return

        raise AdapterError(f"unsupported structured output: {dest_ext}")


def _normalize_structured_ext(ext: str) -> str:
    value = ext.lower().lstrip(".")
    if value == "yml":
        return "yaml"
    return value
