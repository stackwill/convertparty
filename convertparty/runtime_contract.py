from __future__ import annotations

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 3923
DEFAULT_CONTAINER_PORT = 3923
WINDOWS_CONFIG_SUBDIR = ("convertparty", "config")
WINDOWS_STATE_SUBDIR = ("convertparty", "state")
CONTAINER_NAME = "convertparty"
CONTAINER_CONFIG_DIR = "/var/lib/convertparty/config"
CONTAINER_STATE_DIR = "/var/lib/convertparty/state"
ENV_IMAGE = "CONVERTPARTY_IMAGE"
ENV_CONTAINER_NAME = "CONVERTPARTY_CONTAINER_NAME"
