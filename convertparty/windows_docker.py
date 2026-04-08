from __future__ import annotations

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess

from convertparty.runtime_contract import (
    CONTAINER_CONFIG_DIR,
    CONTAINER_NAME,
    CONTAINER_STATE_DIR,
    DEFAULT_CONTAINER_PORT,
    DEFAULT_PORT,
    ENV_CONTAINER_NAME,
    ENV_IMAGE,
    WINDOWS_CONFIG_SUBDIR,
    WINDOWS_STATE_SUBDIR,
)

DEFAULT_IMAGE = "ghcr.io/convertparty/convertparty:latest"


@dataclass(frozen=True)
class WindowsPaths:
    config_dir: Path
    state_dir: Path


@dataclass(frozen=True)
class DockerCheckResult:
    cli_found: bool
    daemon_reachable: bool

    @property
    def ok(self) -> bool:
        return self.cli_found and self.daemon_reachable


def windows_paths() -> WindowsPaths:
    config_dir = Path(os.environ["APPDATA"]).joinpath(*WINDOWS_CONFIG_SUBDIR)
    state_dir = Path(os.environ["LOCALAPPDATA"]).joinpath(*WINDOWS_STATE_SUBDIR)
    config_dir.mkdir(parents=True, exist_ok=True)
    state_dir.mkdir(parents=True, exist_ok=True)
    return WindowsPaths(config_dir=config_dir, state_dir=state_dir)


def windows_requirement_message() -> str:
    return "Convertparty on Windows requires Docker Desktop. Install or start Docker Desktop, then rerun this file."


def check_docker_desktop() -> DockerCheckResult:
    docker = shutil.which("docker")
    if docker is None:
        return DockerCheckResult(cli_found=False, daemon_reachable=False)
    probe = subprocess.run(
        [docker, "info"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return DockerCheckResult(cli_found=True, daemon_reachable=probe.returncode == 0)


def resolve_image_ref(*, default_image: str = DEFAULT_IMAGE) -> str:
    return os.environ.get(ENV_IMAGE, default_image)


def resolve_container_name() -> str:
    return os.environ.get(ENV_CONTAINER_NAME, CONTAINER_NAME)


def build_docker_run_args(
    *,
    image_ref: str,
    host_port: int,
    container_name: str,
    paths: WindowsPaths,
) -> list[str]:
    return [
        "docker",
        "run",
        "--detach",
        "--name",
        container_name,
        "--publish",
        f"{host_port}:{DEFAULT_CONTAINER_PORT}",
        "--volume",
        f"{paths.config_dir}:{CONTAINER_CONFIG_DIR}",
        "--volume",
        f"{paths.state_dir}:{CONTAINER_STATE_DIR}",
        image_ref,
        "--state-dir",
        CONTAINER_STATE_DIR,
    ]


def replace_managed_container(*, container_name: str) -> None:
    inspect = subprocess.run(
        ["docker", "container", "inspect", container_name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if inspect.returncode != 0:
        return
    remove = subprocess.run(
        ["docker", "rm", "-f", container_name],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if remove.returncode != 0:
        raise RuntimeError(f"failed to remove managed container: {container_name}")


def ensure_image_present(image_ref: str) -> None:
    inspect = subprocess.run(
        ["docker", "image", "inspect", image_ref],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if inspect.returncode == 0:
        return
    pull = subprocess.run(
        ["docker", "pull", image_ref],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if pull.returncode != 0:
        raise RuntimeError(f"failed to pull image: {image_ref}")


def _parse_windows_launcher_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="convertparty", add_help=False)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args, _unknown = parser.parse_known_args(argv)
    return args


def _print_launcher_error(message: str) -> int:
    print(message, flush=True)
    return 1


def launch_windows_mode(argv: list[str]) -> int:
    args = _parse_windows_launcher_args(argv)
    paths = windows_paths()
    docker = check_docker_desktop()
    if not docker.ok:
        print(windows_requirement_message(), flush=True)
        return 1

    image_ref = resolve_image_ref()
    container_name = resolve_container_name()
    try:
        ensure_image_present(image_ref)
    except RuntimeError:
        return _print_launcher_error(f"Unable to prepare image: {image_ref}")

    try:
        replace_managed_container(container_name=container_name)
    except RuntimeError:
        return _print_launcher_error(f"Unable to replace managed container: {container_name}")

    run_args = build_docker_run_args(
        image_ref=image_ref,
        host_port=args.port,
        container_name=container_name,
        paths=paths,
    )
    launched = subprocess.run(
        run_args,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if launched.returncode != 0:
        return _print_launcher_error("Unable to start Docker container.")

    print("convertparty windows mode", flush=True)
    print("using Docker Desktop", flush=True)
    print(f"image: {image_ref}", flush=True)
    print(f"config dir: {paths.config_dir}", flush=True)
    print(f"state dir: {paths.state_dir}", flush=True)
    print(f"available @ http://127.0.0.1:{args.port}/", flush=True)
    return 0
