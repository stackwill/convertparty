from __future__ import annotations

import importlib.util
import importlib.metadata
import os
from pathlib import Path
import base64
import shutil
import subprocess
import tarfile


BOOTSTRAP_TEMPLATE = """#!/usr/bin/env python3
from __future__ import annotations

import atexit
import base64
import json
import os
from pathlib import Path
import runpy
import shutil
import signal
import sys
import tarfile
import tempfile
import time

PAYLOAD = \"\"\"__PAYLOAD__\"\"\"


def _supports_color() -> bool:
    return (
        hasattr(sys.stdout, "isatty")
        and sys.stdout.isatty()
        and os.environ.get("NO_COLOR") is None
    )


def _ansi(text: str, *codes: str) -> str:
    if not _supports_color() or not codes:
        return text
    return "\\033[" + ";".join(codes) + "m" + text + "\\033[0m"


def _emit_sfx(label: str, value: str) -> None:
    prefix = _ansi("[SFX]", "1", "38;2;237;196;77")
    name = _ansi(label.ljust(10), "38;2;122;203;255")
    body = _ansi(value, "38;2;224;228;232")
    print(prefix + " " + name + " " + body)


def _pick_workdir() -> Path:
    candidates = []
    for key in ("CONVERTPARTY_SFX_DIR", "XDG_CACHE_HOME", "TMPDIR", "TEMP", "TMP"):
        value = os.environ.get(key)
        if value:
            base = Path(value).expanduser()
            if key == "XDG_CACHE_HOME":
                base = base / "convertparty-sfx"
            candidates.append(base)

    home = Path.home()
    candidates.extend(
        [
            home / ".cache" / "convertparty-sfx",
            home / ".local" / "state" / "convertparty-sfx",
            Path("/var/tmp") / "convertparty-sfx",
            Path(tempfile.gettempdir()) / "convertparty-sfx",
        ]
    )

    seen = set()
    for base in candidates:
        base = base.expanduser()
        if base in seen:
            continue
        seen.add(base)
        try:
            base.mkdir(parents=True, exist_ok=True)
            test = tempfile.mkdtemp(prefix="convertparty-sfx-", dir=str(base))
            return Path(test)
        except OSError:
            continue

    raise RuntimeError("could not find a writable extraction directory for convertparty")


def _runtime_marker_path(work: Path) -> Path:
    return work / ".convertparty-sfx-run.json"


def _write_runtime_marker(work: Path) -> None:
    _runtime_marker_path(work).write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "started_at": int(time.time()),
            }
        )
    )


def _pid_is_running(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _remove_tree(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def _cleanup_stale_workdirs(current: Path) -> list[str]:
    removed: list[str] = []
    parent = current.parent
    for candidate in parent.iterdir():
        if candidate == current or not candidate.is_dir():
            continue
        if not candidate.name.startswith("convertparty-sfx-"):
            continue

        marker = _runtime_marker_path(candidate)
        if not marker.exists():
            continue
        try:
            payload = json.loads(marker.read_text())
            if _pid_is_running(int(payload.get("pid", 0))):
                continue
        except (OSError, ValueError, json.JSONDecodeError):
            continue
        _remove_tree(candidate)
        removed.append(candidate.name)
    return removed


def _stash_post_startup_notes(notes: list[str]) -> None:
    if notes:
        os.environ["CONVERTPARTY_POST_STARTUP_NOTES"] = json.dumps(notes)


def _install_cleanup_handlers(work: Path) -> None:
    atexit.register(_remove_tree, work)

    def _handle_signal(signum: int, _frame: object) -> None:
        signal_name = signal.Signals(signum).name
        _emit_sfx("cleanup", f"received {signal_name}, removing extracted bundle")
        _remove_tree(work)
        _emit_sfx("cleanup", "ok done!")
        raise SystemExit(128 + signum)

    for signum in (signal.SIGINT, signal.SIGTERM):
        signal.signal(signum, _handle_signal)


def _run_windows_mode(work: Path, removed_dirs: list[str]) -> None:
    post_startup_notes = [
        f"SFX cleanup removed stale extracted bundle: {name}"
        for name in removed_dirs
    ]
    if not post_startup_notes:
        post_startup_notes.append("SFX cleanup found no stale extracted bundles.")
    _stash_post_startup_notes(post_startup_notes)
    _emit_sfx("step", "handing off to convertparty windows launcher")
    sys.path.insert(0, str(work / "pylib"))
    sys.path.insert(0, str(work))
    os.chdir(work)
    runpy.run_module("convertparty.main", run_name="__main__")


def main() -> None:
    work = _pick_workdir()
    _write_runtime_marker(work)
    removed_dirs = _cleanup_stale_workdirs(work)
    _install_cleanup_handlers(work)
    payload_path = work / "payload.tar.gz"
    _emit_sfx("step", "selected extraction workspace")
    payload_path.write_bytes(base64.b64decode(PAYLOAD.encode("ascii")))
    _emit_sfx("this is", "convertparty 0.1.0")
    _emit_sfx("archive", str(Path(sys.argv[0]).resolve()))
    _emit_sfx("python bin", sys.executable)
    _emit_sfx("python ver", sys.version.split()[0])
    _emit_sfx("bundle dir", str(work))
    _emit_sfx("step", "unpacking bundled runtime payload")
    print("")
    with tarfile.open(payload_path, "r:gz") as tf:
        tf.extractall(work)
    if sys.platform == "win32":
        _run_windows_mode(work, removed_dirs)
        return
    _emit_sfx("step", "configuring bundled tool environment")
    bin_dir = work / "tools" / "linux-x86_64" / "bin"
    lib_dir = work / "tools" / "linux-x86_64" / "lib"
    os.environ["PATH"] = f"{bin_dir}:{os.environ.get('PATH', '')}" if os.environ.get("PATH") else str(bin_dir)
    if lib_dir.exists():
        os.environ["LD_LIBRARY_PATH"] = f"{lib_dir}:{os.environ.get('LD_LIBRARY_PATH', '')}" if os.environ.get("LD_LIBRARY_PATH") else str(lib_dir)
    magick_config = work / "tools" / "linux-x86_64" / "etc" / "ImageMagick-7"
    if magick_config.exists():
        os.environ["MAGICK_CONFIGURE_PATH"] = str(magick_config)
    magick_lib_root = work / "tools" / "linux-x86_64" / "lib" / "ImageMagick-7.1.2"
    magick_coders = magick_lib_root / "modules-Q16HDRI" / "coders"
    magick_filters = magick_lib_root / "modules-Q16HDRI" / "filters"
    if magick_coders.exists():
        os.environ["MAGICK_CODER_MODULE_PATH"] = str(magick_coders)
    if magick_filters.exists():
        os.environ["MAGICK_CODER_FILTER_PATH"] = str(magick_filters)
    tectonic_cache = work / "tools" / "linux-x86_64" / "cache" / "Tectonic"
    if tectonic_cache.exists():
        os.environ["TECTONIC_CACHE_DIR"] = str(tectonic_cache)
    post_startup_notes = [
        f"SFX cleanup removed stale extracted bundle: {name}"
        for name in removed_dirs
    ]
    if not post_startup_notes:
        post_startup_notes.append("SFX cleanup found no stale extracted bundles.")
    _stash_post_startup_notes(post_startup_notes)
    _emit_sfx("step", "handing off to convertparty runtime")
    sys.argv = [sys.argv[0], "--bundle-dir", str(work / "tools" / "linux-x86_64"), *sys.argv[1:]]
    sys.path.insert(0, str(work / "pylib"))
    sys.path.insert(0, str(work))
    os.chdir(work)
    runpy.run_module("convertparty.main", run_name="__main__")


if __name__ == "__main__":
    main()
"""

BUILD_META_PATH = Path("build/generated/convertparty/_build_meta.py")
FALLBACK_IMAGE_REPOSITORY = "ghcr.io/convertparty/convertparty"


def _copy_package(name: str, target_root: Path) -> None:
    spec = importlib.util.find_spec(name)
    if spec is None or spec.origin is None:
        raise RuntimeError(f"missing Python dependency for SFX build: {name}")

    if spec.submodule_search_locations:
        source = Path(next(iter(spec.submodule_search_locations)))
        shutil.copytree(
            source,
            target_root / source.name,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.so", "*.pyd"),
        )
        return

    source = Path(spec.origin)
    shutil.copy2(source, target_root / source.name)


def _copy_dist_info(distribution_name: str, target_root: Path) -> None:
    distribution = importlib.metadata.distribution(distribution_name)
    source = Path(distribution._path)
    shutil.copytree(
        source,
        target_root / source.name,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__"),
    )


def detect_default_image_repository(root: Path) -> str:
    override = os.environ.get("CONVERTPARTY_IMAGE_REPOSITORY", "").strip()
    if override:
        return override

    try:
        remote = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=root,
            capture_output=True,
            check=False,
            text=True,
        )
    except OSError:
        return FALLBACK_IMAGE_REPOSITORY

    if remote.returncode != 0:
        return FALLBACK_IMAGE_REPOSITORY

    remote_url = remote.stdout.strip()
    if remote_url.startswith("git@github.com:"):
        repo_path = remote_url.removeprefix("git@github.com:")
    elif remote_url.startswith("https://github.com/"):
        repo_path = remote_url.removeprefix("https://github.com/")
    else:
        return FALLBACK_IMAGE_REPOSITORY

    repo_path = repo_path.removesuffix(".git").strip("/")
    if repo_path.count("/") != 1:
        return FALLBACK_IMAGE_REPOSITORY
    return f"ghcr.io/{repo_path}"


def write_build_meta(root: Path) -> Path:
    target = root / BUILD_META_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'DEFAULT_IMAGE_REPOSITORY = "{}"\n'.format(detect_default_image_repository(root)),
        encoding="utf-8",
    )
    return target


def stage_python_libs(root: Path) -> Path:
    target = root / "build" / "pylib"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True, exist_ok=True)
    for package in ("jinja2", "markupsafe", "werkzeug", "yq", "argcomplete", "yaml", "tomlkit"):
        _copy_package(package, target)
    _copy_package("xmltodict", target)
    for distribution in ("Jinja2", "MarkupSafe", "Werkzeug", "yq", "argcomplete", "PyYAML", "tomlkit", "xmltodict"):
        _copy_dist_info(distribution, target)
    return target


def build_sfx() -> Path:
    root = Path(__file__).resolve().parents[1]
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    payload = dist / "payload.tar.gz"
    pylib_dir = stage_python_libs(root)
    build_meta = write_build_meta(root)

    with tarfile.open(payload, "w:gz") as tf:
        tf.add(root / "convertparty", arcname="convertparty")
        tf.add(build_meta, arcname="convertparty/_build_meta.py")
        tf.add(pylib_dir, arcname="pylib")
        tf.add(root / "pyproject.toml", arcname="pyproject.toml")
        tools_dir = root / "build" / "tools"
        if tools_dir.exists():
            tf.add(tools_dir, arcname="tools")

    blob = base64.b64encode(payload.read_bytes()).decode("ascii")
    target = dist / "convertparty-sfx.py"
    target.write_text(BOOTSTRAP_TEMPLATE.replace("__PAYLOAD__", blob))
    target.chmod(0o755)
    return target


if __name__ == "__main__":
    artifact = build_sfx()
    print(artifact)
