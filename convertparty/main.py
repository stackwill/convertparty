from __future__ import annotations

import argparse
import os
from pathlib import Path
import platform
import socket
import sys

from werkzeug.serving import WSGIRequestHandler, make_server

from convertparty import __version__
from convertparty.app import create_app
from convertparty.qr import qr_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="convertparty")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=3923)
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
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}" if env.get("PATH") else str(bin_dir)
    if lib_dir.exists():
        env["LD_LIBRARY_PATH"] = f"{lib_dir}:{env.get('LD_LIBRARY_PATH', '')}" if env.get("LD_LIBRARY_PATH") else str(lib_dir)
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
    names = ("ffmpeg", "magick", "pandoc", "tectonic", "7z")
    tool_bin = bundle_dir / "bin" if bundle_dir else None
    status: dict[str, str] = {}
    for name in names:
        bundled = tool_bin / name if tool_bin is not None else None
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
    tool_line = " | ".join(f"{name} {status}" for name, status in tool_status.items())
    return "\n".join(
        [
            f"convertparty v{version}",
            f"archive: {Path(sys.argv[0]).resolve()}",
            f"python: {python_desc} @ {sys.executable}",
            f"state dir: {state_dir}",
            f"bundle dir: {bundle_dir}",
            f"tools: {tool_line}",
        ]
    )


def main() -> None:
    args = build_parser().parse_args()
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
    print(banner, flush=True)
    announce = format_announce_lines(args.host, args.port)
    if args.host == "0.0.0.0":
        lan_ip = discover_lan_ip()
        if lan_ip:
            announce.append(f"available @ http://{lan_ip}:{args.port}/")
    for line in announce:
        print(line, flush=True)
    if args.qr:
        qr_target = next((line.split(" ", 2)[-1] for line in reversed(announce) if "127.0.0.1" not in line), announce[0].split(" ", 2)[-1])
        print("", flush=True)
        print(qr_text(qr_target), flush=True)
        print("", flush=True)
    app = create_app(state_dir=state_dir, bundle_dir=args.bundle_dir)
    server = make_server(args.host, args.port, app, threaded=True, request_handler=QuietRequestHandler)
    server.serve_forever()


if __name__ == "__main__":
    main()
