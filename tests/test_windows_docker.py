from __future__ import annotations

from pathlib import Path

import pytest

from convertparty.runtime_contract import (
    CONTAINER_CONFIG_DIR,
    CONTAINER_NAME,
    CONTAINER_STATE_DIR,
    DEFAULT_CONTAINER_PORT,
)
from convertparty.windows_docker import (
    DockerCheckResult,
    WindowsPaths,
    build_docker_run_args,
    check_docker_desktop,
    ensure_image_present,
    replace_managed_container,
    resolve_container_name,
    resolve_image_ref,
    windows_paths,
    windows_requirement_message,
)


def test_windows_paths_uses_expected_appdata_locations(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    appdata = tmp_path / "Roaming"
    localappdata = tmp_path / "Local"
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(localappdata))

    paths = windows_paths()

    assert paths.config_dir == appdata / "convertparty" / "config"
    assert paths.state_dir == localappdata / "convertparty" / "state"
    assert paths.config_dir.exists()
    assert paths.state_dir.exists()


def test_windows_requirement_message_is_exact():
    assert (
        windows_requirement_message()
        == "Convertparty on Windows requires Docker Desktop. Install or start Docker Desktop, then rerun this file."
    )


def test_check_docker_desktop_reports_missing_cli(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("convertparty.windows_docker.shutil.which", lambda _name: None)

    assert check_docker_desktop() == DockerCheckResult(cli_found=False, daemon_reachable=False)


def test_check_docker_desktop_reports_unreachable_daemon(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr("convertparty.windows_docker.shutil.which", lambda _name: "docker")

    def fake_run(args: list[str], **_: object):
        assert args == ["docker", "info"]
        return type("Result", (), {"returncode": 1})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    assert check_docker_desktop() == DockerCheckResult(cli_found=True, daemon_reachable=False)


def test_resolve_image_ref_prefers_environment_override(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CONVERTPARTY_IMAGE", "ghcr.io/acme/convertparty:v0.1.0")

    assert resolve_image_ref(default_image="ghcr.io/example/convertparty:latest") == "ghcr.io/acme/convertparty:v0.1.0"


def test_resolve_container_name_prefers_environment_override(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CONVERTPARTY_CONTAINER_NAME", "convertparty-dev")

    assert resolve_container_name() == "convertparty-dev"


def test_build_docker_run_args_mounts_config_and_state(tmp_path: Path):
    args = build_docker_run_args(
        image_ref="ghcr.io/example/convertparty:latest",
        host_port=4010,
        container_name=CONTAINER_NAME,
        paths=WindowsPaths(
            config_dir=tmp_path / "config",
            state_dir=tmp_path / "state",
        ),
    )

    assert args[:3] == ["docker", "run", "--detach"]
    assert args[3:5] == ["--name", CONTAINER_NAME]
    assert f"4010:{DEFAULT_CONTAINER_PORT}" in args
    assert f"{tmp_path / 'config'}:{CONTAINER_CONFIG_DIR}" in args
    assert f"{tmp_path / 'state'}:{CONTAINER_STATE_DIR}" in args
    assert args[-3:] == ["ghcr.io/example/convertparty:latest", "--state-dir", CONTAINER_STATE_DIR]


def test_replace_managed_container_removes_old_container(monkeypatch: pytest.MonkeyPatch):
    commands: list[list[str]] = []

    def fake_run(args: list[str], **_: object):
        commands.append(args)
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    replace_managed_container(container_name="convertparty")

    assert commands == [
        ["docker", "container", "inspect", "convertparty"],
        ["docker", "rm", "-f", "convertparty"],
    ]


def test_replace_managed_container_skips_absent_container(monkeypatch: pytest.MonkeyPatch):
    commands: list[list[str]] = []

    def fake_run(args: list[str], **_: object):
        commands.append(args)
        code = 1 if args[:3] == ["docker", "container", "inspect"] else 0
        return type("Result", (), {"returncode": code})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    replace_managed_container(container_name="convertparty")

    assert commands == [["docker", "container", "inspect", "convertparty"]]


def test_ensure_image_present_pulls_when_image_missing(monkeypatch: pytest.MonkeyPatch):
    commands: list[list[str]] = []

    def fake_run(args: list[str], **_: object):
        commands.append(args)
        code = 1 if args[:3] == ["docker", "image", "inspect"] else 0
        return type("Result", (), {"returncode": code})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    ensure_image_present("ghcr.io/example/convertparty:latest")

    assert commands == [
        ["docker", "image", "inspect", "ghcr.io/example/convertparty:latest"],
        ["docker", "pull", "ghcr.io/example/convertparty:latest"],
    ]
