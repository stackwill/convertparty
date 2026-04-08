from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import socket
import sys

from werkzeug.serving import WSGIRequestHandler, make_server

from convertparty import __version__
from convertparty.app import create_app
from convertparty.qr import qr_text
from convertparty.runtime_contract import DEFAULT_HOST, DEFAULT_PORT

try:
    from convertparty.windows_docker import launch_windows_mode
except ModuleNotFoundError as exc:
    if exc.name != "convertparty.windows_docker":
        raise

    def launch_windows_mode(*, argv: list[str]) -> int:
        raise RuntimeError("windows launcher is not available")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="convertparty")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--bundle-dir", type=Path)
    parser.set_defaults(qr=True)
    parser.add_argument("--qr", dest="qr", action="store_true")
    parser.add_argument("--no-qr", dest="qr", action="store_false")
    return parser


class QuietRequestHandler(WSGIRequestHandler):
    def log_request(self, _code="-", _size="-") -> None:
        return

    def log_error(self, _format: str, *_args: object) -> None:
        return


def choose_state_dir(explicit: Path | None) -> Path:
    if explicit is not None:
        explicit.mkdir(parents=True, exist_ok=True)
        return explicit
    xdg_state = os.environ.get("XDG_STATE_HOME")
    base = Path(xdg_state) if xdg_state else Path.home() / ".local" / "state"
    state_dir = base / "convertparty"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir


def prefer_bundled_tools(bundle_root: Path) -> dict[str, str]:
    env = dict(os.environ)
    bin_dir = bundle_root / "bin"
    lib_dir = bundle_root / "lib"
    libreoffice_program = bundle_root / "opt" / "libreoffice" / "program"
    calibre_root = bundle_root / "opt" / "calibre"
    calibre_lib = calibre_root / "lib"
    calibre_share = calibre_root / "share" / "calibre"
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}" if env.get("PATH") else str(bin_dir)
    if lib_dir.exists():
        env["LD_LIBRARY_PATH"] = f"{lib_dir}:{env.get('LD_LIBRARY_PATH', '')}" if env.get("LD_LIBRARY_PATH") else str(lib_dir)
    if libreoffice_program.exists():
        env["LD_LIBRARY_PATH"] = (
            f"{libreoffice_program}:{env.get('LD_LIBRARY_PATH', '')}"
            if env.get("LD_LIBRARY_PATH")
            else str(libreoffice_program)
        )
    magick_config = bundle_root / "etc" / "ImageMagick-7"
    if magick_config.exists():
        env["MAGICK_CONFIGURE_PATH"] = str(magick_config)
    magick_lib_root = bundle_root / "lib" / "ImageMagick-7.1.2"
    magick_coders = magick_lib_root / "modules-Q16HDRI" / "coders"
    magick_filters = magick_lib_root / "modules-Q16HDRI" / "filters"
    if magick_coders.exists():
        env["MAGICK_CODER_MODULE_PATH"] = str(magick_coders)
    if magick_filters.exists():
        env["MAGICK_CODER_FILTER_PATH"] = str(magick_filters)
    tectonic_cache = bundle_root / "cache" / "Tectonic"
    if tectonic_cache.exists():
        env["TECTONIC_CACHE_DIR"] = str(tectonic_cache)
    if calibre_lib.exists():
        env["CALIBRE_PYTHON_PATH"] = str(calibre_lib)
        env["CALIBRE_EXTENSIONS_PATH"] = str(calibre_lib / "calibre" / "plugins")
        env["CALIBRE_EXECUTABLES_PATH"] = str(bin_dir)
    if calibre_share.exists():
        env["CALIBRE_RESOURCES_PATH"] = str(calibre_share)
        system_plugins = calibre_share / "system-plugins"
        if system_plugins.exists():
            env["CALIBRE_SYSTEM_PLUGINS_PATH"] = str(system_plugins)
    return env


def format_announce_lines(host: str, port: int) -> list[str]:
    visible_host = "127.0.0.1" if host == "0.0.0.0" else host
    return [f"available @ http://{visible_host}:{port}/"]


def discover_lan_ip() -> str | None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 80))
        address = sock.getsockname()[0]
        return address if address and not address.startswith("127.") else None
    except OSError:
        return None
    finally:
        sock.close()


def tool_status_map(bundle_dir: Path | None) -> dict[str, str]:
    names = ("ffmpeg", "jq", "duckdb", "magick", "pandoc", "tectonic", "7z", "soffice", "ebook-convert", "pdftotext", "yq", "xq", "tomlq", "dcraw")
    tool_bin = bundle_dir / "bin" if bundle_dir else None
    status: dict[str, str] = {}
    for name in names:
        bundled = tool_bin / name if tool_bin is not None else None
        if name == "dcraw":
            bundled_alt = tool_bin / "dcraw_emu" if tool_bin is not None else None
            if (bundled is not None and bundled.exists()) or (bundled_alt is not None and bundled_alt.exists()):
                status[name] = "bundled"
            elif _which("dcraw") or _which("dcraw_emu"):
                status[name] = "host"
            else:
                status[name] = "missing"
            continue
        if bundled is not None and bundled.exists():
            status[name] = "bundled"
        elif _which(name):
            status[name] = "host"
        else:
            status[name] = "missing"
    return status


def _which(name: str) -> str | None:
    for part in os.environ.get("PATH", "").split(":"):
        candidate = Path(part) / name
        if candidate.exists():
            return str(candidate)
    return None


def format_startup_banner(
    version: str,
    python_desc: str,
    state_dir: Path,
    bundle_dir: Path,
    tool_status: dict[str, str],
) -> str:
    return "\n".join(
        [
            f"convertparty v{version}",
            f"archive: {Path(sys.argv[0]).resolve()}",
            f"python: {python_desc} @ {sys.executable}",
            f"state dir: {state_dir}",
            f"bundle dir: {bundle_dir}",
            "tools:",
            *[f"  {name} {status}" for name, status in tool_status.items()],
        ]
    )


def _supports_color() -> bool:
    return (
        hasattr(sys.stdout, "isatty")
        and sys.stdout.isatty()
        and os.environ.get("NO_COLOR") is None
    )


def _ansi(text: str, *codes: str) -> str:
    if not _supports_color() or not codes:
        return text
    return "\033[" + ";".join(codes) + "m" + text + "\033[0m"


def _fg(r: int, g: int, b: int) -> str:
    return f"38;2;{r};{g};{b}"


def _timestamp() -> str:
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def _emit_console_line(label: str, message: str, *, color: tuple[int, int, int]) -> None:
    stamp = _ansi(_timestamp(), _fg(70, 190, 235))
    tag = _ansi(label.ljust(10), _fg(*color), "1")
    print(f"{stamp} {tag} {message}", flush=True)


def _print_styled_tool_statuses(tool_status: dict[str, str]) -> None:
    status_colors = {
        "bundled": (92, 232, 153),
        "host": (77, 196, 255),
        "missing": (221, 120, 196),
    }
    _emit_console_line("tools", _ansi("runtime support", _fg(224, 228, 232)), color=(104, 220, 185))
    for name, status in tool_status.items():
        _emit_console_line(
            "tool",
            _ansi(name, _fg(237, 196, 77), "1")
            + " "
            + _ansi(status, _fg(*status_colors.get(status, (224, 228, 232)))),
            color=(104, 220, 185),
        )


def _print_styled_startup(
    *,
    version: str,
    python_desc: str,
    state_dir: Path,
    bundle_dir: Path,
    tool_status: dict[str, str],
    announce: list[str],
) -> None:
    _emit_console_line("boot", _ansi(f"convertparty v{version}", _fg(235, 239, 245), "1"), color=(237, 196, 77))
    _emit_console_line(
        "runtime",
        _ansi(f"archive: {Path(sys.argv[0]).resolve()}", _fg(224, 228, 232)),
        color=(122, 203, 255),
    )
    _emit_console_line(
        "runtime",
        _ansi(f"python: {python_desc} @ {sys.executable}", _fg(224, 228, 232)),
        color=(122, 203, 255),
    )
    _emit_console_line("state", _ansi(str(state_dir), _fg(224, 228, 232)), color=(237, 196, 77))
    _emit_console_line("bundle", _ansi(str(bundle_dir), _fg(224, 228, 232)), color=(214, 162, 86))
    _print_styled_tool_statuses(tool_status)
    print("", flush=True)
    for url in announce:
        _emit_console_line("listen", _ansi(url, _fg(224, 228, 232)), color=(122, 203, 255))


def _post_startup_notes() -> list[str]:
    raw = os.environ.pop("CONVERTPARTY_POST_STARTUP_NOTES", "").strip()
    if not raw:
        return []
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return [raw]
    if not isinstance(payload, list):
        return [raw]
    return [str(item) for item in payload if str(item).strip()]


def _run_linux_mode(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    state_dir = choose_state_dir(args.state_dir)
    bundle_dir = args.bundle_dir or state_dir / "bundle"
    env = prefer_bundled_tools(bundle_dir) if args.bundle_dir else dict(os.environ)
    os.environ.update(env)
    tool_status = tool_status_map(args.bundle_dir)
    banner = format_startup_banner(
        version=__version__,
        python_desc=platform.python_implementation() + " " + platform.python_version(),
        state_dir=state_dir,
        bundle_dir=bundle_dir,
        tool_status=tool_status,
    )
    announce = format_announce_lines(args.host, args.port)
    if args.host == "0.0.0.0":
        lan_ip = discover_lan_ip()
        if lan_ip:
            announce.append(f"available @ http://{lan_ip}:{args.port}/")
    if _supports_color():
        _print_styled_startup(
            version=__version__,
            python_desc=platform.python_implementation() + " " + platform.python_version(),
            state_dir=state_dir,
            bundle_dir=bundle_dir,
            tool_status=tool_status,
            announce=announce,
        )
    else:
        print(banner, flush=True)
        for line in announce:
            print(line, flush=True)
    if args.qr:
        qr_target = next((line.split(" ", 2)[-1] for line in reversed(announce) if "127.0.0.1" not in line), announce[0].split(" ", 2)[-1])
        if _supports_color():
            _emit_console_line("qr-code", _ansi(qr_target, _fg(224, 228, 232)), color=(237, 196, 77))
            print("", flush=True)
            print(qr_text(qr_target, ansi=True), flush=True)
            print("", flush=True)
        else:
            print("", flush=True)
            print(qr_text(qr_target), flush=True)
            print("", flush=True)
    for note in _post_startup_notes():
        if _supports_color():
            _emit_console_line("cleanup", _ansi(note, _fg(224, 228, 232)), color=(214, 162, 86))
        else:
            print(note, flush=True)
    app = create_app(state_dir=state_dir, bundle_dir=args.bundle_dir)
    server = make_server(args.host, args.port, app, threaded=True, request_handler=QuietRequestHandler)
    server.serve_forever()
    return 0


def run(argv: list[str] | None = None) -> int:
    if sys.platform == "win32":
        return launch_windows_mode(argv=list(argv or sys.argv[1:]))
    _run_linux_mode(argv)
    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
