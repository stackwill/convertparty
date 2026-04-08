# convertparty

Linux-first bulk file conversion appliance with a `copyparty`-style web UI.

## Release Artifact

The main build output for this project is the self-extracting SFX in [`dist/convertparty-sfx.py`](/home/will/code/convertparty/dist/convertparty-sfx.py).

When the project is considered "built", that means the current source tree has been packed into a freshly rebuilt SFX payload, not just that the local source files are updated.

The release bundle stages conversion-only copies of the native toolchains it needs, including `ffmpeg`, `ImageMagick`, `pandoc`, `tectonic`, `7z`, `LibreOffice`, and `Calibre`. The LibreOffice and Calibre launchers are wrapped so the staged bundle stays relocatable and does not depend on system install paths.

On Linux, the SFX extracts the bundled runtime and immediately launches `convertparty.main` against the staged Linux tool bundle.

On Windows, the same SFX extracts the Python runtime payload and hands off to the Docker-backed launcher path instead of trying to configure the Linux toolchain directly.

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

That rebuilds the Linux SFX and, when Docker is installed, also performs a local Docker image smoke check. If Docker is missing, the script prints a skip message and still produces the Linux SFX artifacts.

## Docker Image

The repo also supports packaging the appliance as a Docker image. The image copies the staged Linux tools from `build/tools/linux-x86_64`, runs `convertparty.main`, and exposes port `3923`.

Build it after staging tools:

```bash
bash scripts/stage_tools.sh
docker build -t convertparty:local .
docker run --rm -p 3923:3923 convertparty:local
```

The Windows launcher uses this container model: Docker Desktop hosts the Linux appliance runtime, while Windows stores config and state on the host and mounts them into the container.

## Smoke Test

```bash
python -m pytest
python -m convertparty.main --host 127.0.0.1 --port 3923 --qr
```
