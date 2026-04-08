from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess


@dataclass(frozen=True)
class Route:
    domain: str
    adapter_name: str
    input_exts: tuple[str, ...]
    output_ext: str


@dataclass(frozen=True)
class ConversionRequest:
    source_path: Path
    dest_path: Path
    output_ext: str


class AdapterError(RuntimeError):
    pass


def run_subprocess(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 600,
) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            cmd,
            check=True,
            cwd=str(cwd) if cwd is not None else None,
            env=env,
            timeout=timeout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip() if exc.stderr else ""
        raise AdapterError(stderr or f"converter failed: {' '.join(cmd)}") from exc
    except subprocess.TimeoutExpired as exc:
        raise AdapterError(f"converter timed out after {timeout}s") from exc
