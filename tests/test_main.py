from __future__ import annotations

from pathlib import Path

import pytest

import convertparty.main as main_mod
from convertparty.runtime_contract import DEFAULT_CONTAINER_PORT, DEFAULT_HOST, DEFAULT_PORT

from convertparty.main import (
    build_parser,
    choose_state_dir,
    format_announce_lines,
    format_startup_banner,
    prefer_bundled_tools,
    tool_status_map,
)


def test_build_parser_exposes_default_host_and_port():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.host == DEFAULT_HOST
    assert args.port == DEFAULT_PORT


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


def test_prefer_bundled_tools_sets_calibre_env_when_present(tmp_path: Path):
    bundle = tmp_path / "bundle"
    (bundle / "opt" / "calibre" / "lib" / "calibre" / "plugins").mkdir(parents=True)
    (bundle / "opt" / "calibre" / "share" / "calibre").mkdir(parents=True)
    env = prefer_bundled_tools(bundle)
    assert env["CALIBRE_PYTHON_PATH"] == str(bundle / "opt" / "calibre" / "lib")
    assert env["CALIBRE_RESOURCES_PATH"] == str(bundle / "opt" / "calibre" / "share" / "calibre")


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


def test_tool_status_map_reports_bundled_optional_tools(tmp_path: Path):
    bundle = tmp_path / "bundle"
    (bundle / "bin").mkdir(parents=True)
    (bundle / "bin" / "jq").write_text("")
    (bundle / "bin" / "duckdb").write_text("")
    (bundle / "bin" / "pdftotext").write_text("")
    (bundle / "bin" / "yq").write_text("")
    (bundle / "bin" / "xq").write_text("")
    (bundle / "bin" / "tomlq").write_text("")
    (bundle / "bin" / "dcraw_emu").write_text("")
    status = tool_status_map(bundle)
    assert status["jq"] == "bundled"
    assert status["duckdb"] == "bundled"
    assert status["pdftotext"] == "bundled"
    assert status["yq"] == "bundled"
    assert status["xq"] == "bundled"
    assert status["tomlq"] == "bundled"
    assert status["dcraw"] == "bundled"


def test_runtime_contract_defaults_match_launcher_expectations():
    assert DEFAULT_PORT == 3923
    assert DEFAULT_CONTAINER_PORT == 3923


def test_main_dispatches_to_windows_launcher(monkeypatch: pytest.MonkeyPatch):
    called: dict[str, object] = {}

    def fake_launch_windows(*, argv: list[str]) -> int:
        called["argv"] = argv
        return 0

    monkeypatch.setattr(main_mod.sys, "platform", "win32")
    monkeypatch.setattr(main_mod, "launch_windows_mode", fake_launch_windows)

    exit_code = main_mod.run(argv=["--port", "4010"])

    assert exit_code == 0
    assert called["argv"] == ["--port", "4010"]


def test_main_returns_failure_when_windows_launcher_fails(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main_mod.sys, "platform", "win32")
    monkeypatch.setattr(main_mod, "launch_windows_mode", lambda *, argv: 1)

    assert main_mod.run([]) == 1
