from __future__ import annotations

from convertparty import __version__

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 3923
DEFAULT_CONTAINER_PORT = 3923
WINDOWS_CONFIG_SUBDIR = ("convertparty", "config")
WINDOWS_STATE_SUBDIR = ("convertparty", "state")
CONTAINER_NAME = "convertparty"
CONTAINER_CONFIG_DIR = "/var/lib/convertparty/config"
CONTAINER_STATE_DIR = "/var/lib/convertparty/state"
DEFAULT_IMAGE_REPOSITORY = "ghcr.io/convertparty/convertparty"
DEFAULT_IMAGE_TAG = f"v{__version__}"
DEFAULT_IMAGE = f"{DEFAULT_IMAGE_REPOSITORY}:{DEFAULT_IMAGE_TAG}"
ENV_IMAGE = "CONVERTPARTY_IMAGE"
ENV_CONTAINER_NAME = "CONVERTPARTY_CONTAINER_NAME"
