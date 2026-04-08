# convertparty

Linux-first bulk file conversion appliance with a `copyparty`-style web UI.

## Release Artifact

The main build output for this project is the self-extracting SFX in [`dist/convertparty-sfx.py`](/home/will/code/convertparty/dist/convertparty-sfx.py).

When the project is considered "built", that means the current source tree has been packed into a freshly rebuilt SFX payload, not just that the local source files are updated.

The release bundle stages conversion-only copies of the native toolchains it needs, including `ffmpeg`, `ImageMagick`, `pandoc`, `tectonic`, `7z`, `LibreOffice`, and `Calibre`. The LibreOffice and Calibre launchers are wrapped so the staged bundle stays relocatable and does not depend on system install paths.

## Dev

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e . pytest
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

## Smoke Test

```bash
python -m pytest
python -m convertparty.main --host 127.0.0.1 --port 3923 --qr
```
