# convertparty

Linux-first bulk file conversion appliance with a `copyparty`-style web UI.

## Release Artifact

The main build output for this project is the self-extracting SFX in [`dist/convertparty-sfx.py`](/home/will/code/convertparty/dist/convertparty-sfx.py).

When the project is considered "built", that means the current source tree has been packed into a freshly rebuilt SFX payload, not just that the local source files are updated.

The release bundle stages conversion-only copies of the native toolchains it needs, including `ffmpeg`, `ImageMagick`, `pandoc`, `tectonic`, `7z`, `LibreOffice`, and `Calibre`. The LibreOffice and Calibre launchers are wrapped so the staged bundle stays relocatable and does not depend on system install paths.

On Linux, the SFX extracts the bundled runtime and immediately launches `convertparty.main` against the staged Linux tool bundle.

On Windows, the same SFX extracts the Python runtime payload and hands off to the Docker-backed launcher path instead of trying to configure the Linux toolchain directly. That path is provisionary for now: it expects Docker Desktop plus a published container image for the same release.

## Dev

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .[dev]
python -m pytest
```

Run the local web app without building the SFX:

```bash
scripts/run_dev.sh
```

Optional overrides:

```bash
HOST=0.0.0.0 PORT=4010 scripts/run_dev.sh
scripts/run_dev.sh --qr
```

Build the release appliance artifacts:

```bash
bash scripts/build_release.sh
```

That rebuilds the Linux SFX and, when Docker is installed, also performs a local Docker image smoke check that exercises the staged `yq` wrapper. If Docker is missing, the script prints a skip message and still produces the Linux SFX artifacts.

## Docker Image

The repo also supports packaging the appliance as a Docker image. The image copies the staged Linux tools from `build/tools/linux-x86_64`, copies the staged Python support tree from `build/pylib` for wrapper-backed tools such as `yq` / `xq` / `tomlq`, runs `convertparty.main`, and exposes port `3923`.

Build it after staging tools and the bundled Python support tree:

```bash
bash scripts/stage_tools.sh
python scripts/build_sfx.py
docker build -t convertparty:local .
docker run --rm -p 3923:3923 convertparty:local
```

The Windows launcher uses this container model: Docker Desktop hosts the Linux appliance runtime, while Windows stores config and state on the host and mounts them into the container.

By default the Windows launcher resolves a pinned image reference matching the app version at the repository-specific GHCR path baked into the build, for example `ghcr.io/<owner>/<repo>:v0.1.0`. CI stamps that repository path into both the SFX and the Docker image with `CONVERTPARTY_IMAGE_REPOSITORY`. Override the full ref with `CONVERTPARTY_IMAGE` if you need a preview tag or digest-pinned artifact.

This is not a self-contained Windows converter build. It is a Windows launcher for the published Linux container artifact.

## Smoke Test

```bash
python -m pytest
python -m convertparty.main --host 127.0.0.1 --port 3923 --qr
```
