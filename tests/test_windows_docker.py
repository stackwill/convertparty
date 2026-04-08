from __future__ import annotations

from pathlib import Path

import pytest

from convertparty import __version__
from convertparty.runtime_contract import (
    CONTAINER_CONFIG_DIR,
    CONTAINER_NAME,
    CONTAINER_STATE_DIR,
    DEFAULT_CONTAINER_PORT,
    DEFAULT_IMAGE,
    DEFAULT_IMAGE_REPOSITORY,
    DEFAULT_IMAGE_TAG,
)
from convertparty.windows_docker import (
    DockerCheckResult,
    WindowsPaths,
    build_docker_run_args,
    check_docker_desktop,
    ensure_image_present,
    launch_windows_mode,
    replace_managed_container,
    resolve_container_name,
    resolve_image_ref,
    windows_paths,
    windows_requirement_message,
)


def test_dockerfile_runs_convertparty_main_module():
    dockerfile = Path("Dockerfile").read_text()

    assert 'EXPOSE 3923' in dockerfile
    assert 'CMD ["python", "-m", "convertparty.main"' in dockerfile
    assert '"--bundle-dir", "/opt/convertparty/build/tools/linux-x86_64"' in dockerfile


def test_dockerfile_mentions_staged_linux_tools():
    dockerfile = Path("Dockerfile").read_text()

    assert "COPY build/tools/linux-x86_64 ./build/tools/linux-x86_64" in dockerfile


def test_dockerfile_copies_wrapper_support_libs_for_staged_yq_tools():
    dockerfile = Path("Dockerfile").read_text()
    stage_script = Path("scripts/stage_tools.sh").read_text()

    assert 'sys.path.insert(0, str(ROOT / "pylib"))' in stage_script
    assert "COPY build/pylib ./build/pylib" in dockerfile


def test_dockerfile_copies_generated_build_meta():
    dockerfile = Path("Dockerfile").read_text()

    assert "COPY build/generated/convertparty/_build_meta.py ./convertparty/_build_meta.py" in dockerfile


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


def test_default_image_ref_uses_version_tag():
    assert DEFAULT_IMAGE == f"{DEFAULT_IMAGE_REPOSITORY}:{DEFAULT_IMAGE_TAG}"
    assert DEFAULT_IMAGE_TAG == f"v{__version__}"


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
    kwargs_list: list[dict[str, object]] = []

    def fake_run(args: list[str], **_: object):
        commands.append(args)
        kwargs_list.append(_)
        code = 1 if args[:3] == ["docker", "image", "inspect"] else 0
        return type("Result", (), {"returncode": code})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    ensure_image_present("ghcr.io/example/convertparty:latest")

    assert commands == [
        ["docker", "image", "inspect", "ghcr.io/example/convertparty:latest"],
        ["docker", "pull", "ghcr.io/example/convertparty:latest"],
    ]
    assert kwargs_list[1]["stdout"] is not None
    assert kwargs_list[1]["stderr"] is not None


def test_launch_windows_mode_returns_requirement_message_when_docker_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(
        "convertparty.windows_docker.check_docker_desktop",
        lambda: DockerCheckResult(cli_found=False, daemon_reachable=False),
    )

    assert launch_windows_mode([]) == 1
    assert capsys.readouterr().out.strip() == windows_requirement_message()


def test_launch_windows_mode_handles_image_pull_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(
        "convertparty.windows_docker.check_docker_desktop",
        lambda: DockerCheckResult(cli_found=True, daemon_reachable=True),
    )
    monkeypatch.setattr(
        "convertparty.windows_docker.ensure_image_present",
        lambda image_ref: (_ for _ in ()).throw(RuntimeError(f"failed to pull image: {image_ref}")),
    )

    assert launch_windows_mode([]) == 1
    assert "Unable to prepare image:" in capsys.readouterr().out


def test_launch_windows_mode_returns_nonzero_when_docker_run_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    monkeypatch.setenv("APPDATA", str(tmp_path / "Roaming"))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "Local"))
    monkeypatch.setattr(
        "convertparty.windows_docker.check_docker_desktop",
        lambda: DockerCheckResult(cli_found=True, daemon_reachable=True),
    )
    monkeypatch.setattr("convertparty.windows_docker.ensure_image_present", lambda _image_ref: None)
    monkeypatch.setattr("convertparty.windows_docker.replace_managed_container", lambda *, container_name: None)

    def fake_run(args: list[str], **_: object):
        assert args[:2] == ["docker", "run"]
        return type("Result", (), {"returncode": 7})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    assert launch_windows_mode(["--port", "4010"]) == 1
    assert "Unable to start Docker container." in capsys.readouterr().out


def test_launch_windows_mode_prints_short_operator_lines_on_success(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    roaming = tmp_path / "Roaming"
    local = tmp_path / "Local"
    monkeypatch.setenv("APPDATA", str(roaming))
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.setattr(
        "convertparty.windows_docker.check_docker_desktop",
        lambda: DockerCheckResult(cli_found=True, daemon_reachable=True),
    )
    monkeypatch.setattr("convertparty.windows_docker.ensure_image_present", lambda _image_ref: None)
    monkeypatch.setattr("convertparty.windows_docker.replace_managed_container", lambda *, container_name: None)

    def fake_run(args: list[str], **kwargs: object):
        assert args[:2] == ["docker", "run"]
        assert kwargs["stdout"] is not None
        assert kwargs["stderr"] is not None
        return type("Result", (), {"returncode": 0})()

    monkeypatch.setattr("convertparty.windows_docker.subprocess.run", fake_run)

    assert launch_windows_mode(["--port", "4010"]) == 0

    out = capsys.readouterr().out
    assert "convertparty windows mode" in out
    assert "using Docker Desktop" in out
    assert f"image: {DEFAULT_IMAGE}" in out
    assert f"config dir: {roaming / 'convertparty' / 'config'}" in out
    assert f"state dir: {local / 'convertparty' / 'state'}" in out
    assert "available @ http://127.0.0.1:4010/" in out


def test_container_workflow_requests_packages_write_permission():
    workflow = Path(".github/workflows/container.yml").read_text()

    assert "packages: write" in workflow
    assert "ghcr.io" in workflow
    assert "GITHUB_TOKEN" in workflow
    assert "CONVERTPARTY_IMAGE_REPOSITORY: ghcr.io/${{ github.repository }}" in workflow


def test_container_workflow_builds_and_smoke_tests_image():
    workflow = Path(".github/workflows/container.yml").read_text()

    assert "docker build" in workflow
    assert "docker run --rm convertparty:${{ github.sha }} yq -n" in workflow
    assert "http://127.0.0.1:13923/" in workflow
    assert "docker push" in workflow
    assert "GHCR_IMAGE: ${{ env.CONVERTPARTY_IMAGE_REPOSITORY }}" in workflow


def test_release_workflow_builds_linux_sfx_artifact():
    workflow = Path(".github/workflows/release.yml").read_text()

    assert "python scripts/build_sfx.py" in workflow
    assert "dist/convertparty-sfx.py" in workflow
    assert "upload-artifact" in workflow
    assert "CONVERTPARTY_IMAGE_REPOSITORY: ghcr.io/${{ github.repository }}" in workflow
