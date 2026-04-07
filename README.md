# convertparty

Linux-first bulk file conversion appliance with a `copyparty`-style web UI.

## Release Artifact

The main build output for this project is the self-extracting SFX in [`dist/convertparty-sfx.py`](/home/will/code/convertparty/dist/convertparty-sfx.py).

When the project is considered "built", that means the current source tree has been packed into a freshly rebuilt SFX payload, not just that the local source files are updated.

## Dev

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e . pytest
python -m pytest
```

## Smoke Test

```bash
python -m pytest
python -m convertparty.main --host 127.0.0.1 --port 3923 --qr
```
