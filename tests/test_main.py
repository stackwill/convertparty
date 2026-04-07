from __future__ import annotations

from pathlib import Path

from convertparty.main import (
    build_parser,
    choose_state_dir,
    format_announce_lines,
    format_startup_banner,
    prefer_bundled_tools,
)


def test_build_parser_exposes_default_host_and_port():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.host == "0.0.0.0"
    assert args.port == 3923


def test_choose_state_dir_prefers_explicit_path(tmp_path: Path):
    chosen = choose_state_dir(tmp_path / "runtime")
    assert chosen == tmp_path / "runtime"
    assert chosen.exists()


def test_format_announce_lines_includes_http_url():
    lines = format_announce_lines(host="127.0.0.1", port=3923)
    assert "http://127.0.0.1:3923/" in lines[0]


def test_format_startup_banner_mentions_runtime_and_tools():
    banner = format_startup_banner(
        version="0.1.0",
        python_desc="CPython 3.12",
        state_dir=Path("/tmp/convertparty-state"),
        bundle_dir=Path("/tmp/convertparty-sfx-123"),
        tool_status={"ffmpeg": "ok", "magick": "ok", "pandoc": "ok", "tectonic": "ok", "7z": "ok"},
    )
    assert "convertparty v0.1.0" in banner
    assert "tools:" in banner
    assert "bundle dir:" in banner
    assert "archive:" in banner


def test_prefer_bundled_tools_prepends_bundle_bin(tmp_path: Path):
    env = prefer_bundled_tools(tmp_path / "bundle")
    assert env["PATH"].split(":")[0] == str(tmp_path / "bundle" / "bin")


def test_runtime_banner_keeps_compact_structure(tmp_path: Path):
    banner = format_startup_banner(
        version="0.1.0",
        python_desc="CPython 3.12",
        state_dir=tmp_path / "state",
        bundle_dir=tmp_path / "bundle",
        tool_status={"ffmpeg": "ok", "magick": "ok", "pandoc": "ok", "tectonic": "ok", "7z": "ok"},
    )
    assert banner.splitlines()[0] == "convertparty v0.1.0"
    assert "tools:" in banner
    assert "state dir:" in banner
