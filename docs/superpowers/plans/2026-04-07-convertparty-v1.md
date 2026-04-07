# Convertparty V1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Linux-first Python `sfx` conversion appliance with a `copyparty`-style web UI, bundled converter toolchains, batch uploads, queued conversion tasks, and persisted downloadable outputs.

**Architecture:** `convertparty` is a modular monolith. A small Python control plane owns startup, HTTP routing, storage, queueing, restart reconciliation, and UI rendering, while actual conversions run through bundled subprocess adapters such as `ffmpeg`, `ImageMagick`, `pandoc`, `LibreOffice`, and `7z`. The frontend is server-rendered HTML plus minimal JavaScript, intentionally modeled after `copyparty`'s `splash.html` / `splash.css` / `ui.css` split.

**Tech Stack:** Python 3.12+, Jinja2, Werkzeug, pytest, vendored `qrcodegen`, bundled Linux converter binaries, shell scripts for tool bundling, Python-based `sfx` builder

---

## File Structure

### Root and Packaging

- Create: `pyproject.toml`
  Defines the Python package, dependencies, pytest config, and console entrypoint.
- Create: `.gitignore`
  Ignores `.venv`, `.pytest_cache`, `dist`, `build`, extracted tool payloads, and runtime state.
- Create: `README.md`
  Short project bootstrap instructions and local dev commands.
- Create: `scripts/build_sfx.py`
  Builds `dist/convertparty-sfx.py` by embedding a compressed payload and bootstrap launcher.
- Create: `scripts/stage_tools.sh`
  Stages bundled Linux tools into the payload layout.

### Python Package

- Create: `convertparty/__init__.py`
  Package version and public package marker.
- Create: `convertparty/main.py`
  CLI entrypoint, runtime dir selection, `copyparty`-style startup banner, URL announcement, QR output, and server launch.
- Create: `convertparty/app.py`
  Central runtime hub that wires storage, jobs, converter registry, adapters, and web app.
- Create: `convertparty/jobs.py`
  Job models, task models, queue engine, worker threads, and restart reconciliation.
- Create: `convertparty/storage.py`
  Workspace layout, manifest persistence, completed output retention, and download cleanup.
- Create: `convertparty/registry.py`
  Domain/format support table and adapter route resolution.
- Create: `convertparty/convert.py`
  Conversion orchestration per task: inspect, route, run adapter, finalize output.
- Create: `convertparty/web.py`
  Werkzeug app, routes, request parsing, upload handling, polling, and file downloads.
- Create: `convertparty/qr.py`
  Terminal QR generation and optional SVG/PNG output helpers using vendored qrcodegen.
- Create: `convertparty/vendor/__init__.py`
  Vendored package marker.
- Create: `convertparty/vendor/qrcodegen.py`
  Small QR generator dependency vendored into the repo.

### Adapters

- Create: `convertparty/adapters/__init__.py`
  Adapter package marker.
- Create: `convertparty/adapters/common.py`
  Shared subprocess helpers, route result types, and timeout/error mapping.
- Create: `convertparty/adapters/ffmpeg.py`
  Audio/video/image conversions handled by bundled `ffmpeg`.
- Create: `convertparty/adapters/imagemagick.py`
  Image conversion paths handled by bundled `magick`.
- Create: `convertparty/adapters/pandoc.py`
  Text/document/ebook paths handled by bundled `pandoc`.
- Create: `convertparty/adapters/libreoffice.py`
  Office document imports/exports handled by bundled `soffice`.
- Create: `convertparty/adapters/archive.py`
  Direct archive conversions handled by bundled `7z`, without archive expansion.

### UI

- Create: `convertparty/ui/templates/base.html`
  Shared HTML shell and asset links.
- Create: `convertparty/ui/templates/dashboard.html`
  Main conversion dashboard with upload form, format picker, and job lists.
- Create: `convertparty/ui/templates/job.html`
  Per-job detail page with per-file statuses and result links.
- Create: `convertparty/ui/static/ui.css`
  Shared variables, fonts, notifications, and reusable UI primitives inspired by `copyparty/web/ui.css`.
- Create: `convertparty/ui/static/dashboard.css`
  Dashboard layout and appliance page styling inspired by `copyparty/web/splash.css`.
- Create: `convertparty/ui/static/app.js`
  Small polling and progressive enhancement layer.

### Tests

- Create: `tests/test_main.py`
  Startup and CLI behavior.
- Create: `tests/test_registry.py`
  Route selection.
- Create: `tests/test_storage.py`
  Workspace, manifest, and cleanup rules.
- Create: `tests/test_jobs.py`
  Queue lifecycle and restart reconciliation.
- Create: `tests/test_ffmpeg_adapter.py`
  FFmpeg command generation and result handling.
- Create: `tests/test_document_adapters.py`
  ImageMagick, pandoc, and LibreOffice command generation.
- Create: `tests/test_web.py`
  Upload, job detail, polling, and download routes.
- Create: `tests/fixtures/`
  Tiny sample files and generated payloads used by adapter and web tests.

## Task 1: Initialize The Repository And Python Package Skeleton

**Files:**
- Create: `.gitignore`
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `convertparty/__init__.py`
- Create: `convertparty/main.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: Write the failing startup smoke test**

```python
# tests/test_main.py
from convertparty.main import build_parser


def test_build_parser_exposes_default_host_and_port():
    parser = build_parser()
    args = parser.parse_args([])
    assert args.host == "0.0.0.0"
    assert args.port == 3923
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `python -m pytest tests/test_main.py::test_build_parser_exposes_default_host_and_port -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'convertparty'`

- [ ] **Step 3: Create the repo skeleton and minimal package**

```toml
# pyproject.toml
[project]
name = "convertparty"
version = "0.1.0"
description = "Self-contained bulk file conversion appliance"
readme = "README.md"
requires-python = ">=3.12"
dependencies = ["Jinja2>=3.1", "Werkzeug>=3.0"]

[project.scripts]
convertparty = "convertparty.main:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

```python
# convertparty/__init__.py
__all__ = ["__version__"]
__version__ = "0.1.0"
```

```python
# convertparty/main.py
import argparse


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="convertparty")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=3923)
    return parser


def main() -> None:
    build_parser().parse_args()
```

```gitignore
# .gitignore
.venv/
__pycache__/
.pytest_cache/
build/
dist/
runtime/
tools/
```

```md
# README.md

## Dev

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e . pytest
python -m pytest
```
```

- [ ] **Step 4: Run the smoke test again**

Run: `python -m pytest tests/test_main.py::test_build_parser_exposes_default_host_and_port -v`
Expected: PASS

- [ ] **Step 5: Initialize git and commit the bootstrap**

```bash
git init
git add .gitignore pyproject.toml README.md convertparty/__init__.py convertparty/main.py tests/test_main.py
git commit -m "chore: bootstrap convertparty package"
```

## Task 2: Implement Runtime Paths, URL Announcement, And QR Output

**Files:**
- Modify: `convertparty/main.py`
- Create: `convertparty/qr.py`
- Create: `convertparty/vendor/__init__.py`
- Create: `convertparty/vendor/qrcodegen.py`
- Test: `tests/test_main.py`

- [ ] **Step 1: Write failing tests for runtime paths and startup banner**

```python
# tests/test_main.py
from pathlib import Path

from convertparty.main import choose_state_dir, format_announce_lines, format_startup_banner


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
        tool_status={"ffmpeg": "ok", "magick": "ok", "pandoc": "ok", "soffice": "missing", "7z": "ok"},
    )
    assert "[SFX]" in banner
    assert "convertparty v0.1.0" in banner
    assert "tools:" in banner
    assert "bundle dir:" in banner
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_main.py -v`
Expected: FAIL with `ImportError` for `choose_state_dir`, `format_announce_lines`, and `format_startup_banner`

- [ ] **Step 3: Implement runtime dir selection, startup text, and QR helpers**

```python
# convertparty/qr.py
from convertparty.vendor.qrcodegen import QrCode


def qr_text(url: str) -> str:
    qr = QrCode.encode_text(url, QrCode.Ecc.LOW)
    rows = []
    for y in range(0, qr.get_size(), 2):
        row = []
        for x in range(qr.get_size()):
            top = qr.get_module(x, y)
            bot = qr.get_module(x, min(y + 1, qr.get_size() - 1))
            row.append(" " if not top and not bot else "▀" if top and not bot else "▄" if not top and bot else "█")
        rows.append("".join(row))
    return "\n".join(rows)
```

```python
# convertparty/main.py
from pathlib import Path
import argparse
import os
import sys

from convertparty.qr import qr_text


def choose_state_dir(explicit: Path | None) -> Path:
    if explicit:
        explicit.mkdir(parents=True, exist_ok=True)
        return explicit
    base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    state_dir = base / "convertparty"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir


def format_announce_lines(host: str, port: int) -> list[str]:
    url_host = "127.0.0.1" if host == "0.0.0.0" else host
    return [f"available @ http://{url_host}:{port}/"]


def format_startup_banner(
    version: str,
    python_desc: str,
    state_dir: Path,
    bundle_dir: Path,
    tool_status: dict[str, str],
) -> str:
    tools = " | ".join(f"{name} {status}" for name, status in tool_status.items())
    return "\n".join(
        [
            f"[SFX]    this is: convertparty {version}",
            f"[SFX] archive is: {Path(sys.argv[0]).resolve()}",
            f"[SFX] python bin: {sys.executable}",
            f"[SFX] python ver: {python_desc}",
            f"[SFX] bundle dir: {bundle_dir}",
            "",
            f"convertparty v{version}",
            f"state dir: {state_dir}",
            f"tools: {tools}",
        ]
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="convertparty")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=3923)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--qr", action="store_true")
    return parser
```

- [ ] **Step 4: Run the main tests**

Run: `python -m pytest tests/test_main.py -v`
Expected: PASS

- [ ] **Step 5: Commit the startup/runtime work**

```bash
git add convertparty/main.py convertparty/qr.py convertparty/vendor/__init__.py convertparty/vendor/qrcodegen.py tests/test_main.py
git commit -m "feat: add startup announcement and runtime path handling"
```

## Task 3: Build Storage, Job Models, And Worker Queue

**Files:**
- Create: `convertparty/storage.py`
- Create: `convertparty/jobs.py`
- Create: `tests/test_storage.py`
- Create: `tests/test_jobs.py`

- [ ] **Step 1: Write failing tests for manifest persistence and restart reconciliation**

```python
# tests/test_storage.py
from convertparty.storage import Storage


def test_storage_persists_completed_outputs(tmp_path):
    storage = Storage(tmp_path)
    record = storage.create_result(job_id="job-1", task_id="task-1", filename="demo.mp3")
    storage.save_manifest()
    restored = Storage(tmp_path)
    assert restored.results[record.result_id].filename == "demo.mp3"
```

```python
# tests/test_jobs.py
from convertparty.jobs import JobStore, TaskStatus


def test_reconcile_restart_marks_running_tasks_failed(tmp_path):
    store = JobStore(tmp_path)
    job = store.create_job(["demo.wav"], "mp3")
    task = job.tasks[0]
    task.status = TaskStatus.RUNNING
    store.save()
    restored = JobStore(tmp_path)
    restored.reconcile_restart()
    assert restored.jobs[job.job_id].tasks[0].status is TaskStatus.FAILED
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_storage.py tests/test_jobs.py -v`
Expected: FAIL with missing `Storage` and `JobStore`

- [ ] **Step 3: Implement persisted storage and queue models**

```python
# convertparty/storage.py
from dataclasses import asdict, dataclass
from pathlib import Path
import json
import uuid


@dataclass
class ResultRecord:
    result_id: str
    job_id: str
    task_id: str
    filename: str
    downloaded: bool = False


class Storage:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.root / "results.json"
        self.results: dict[str, ResultRecord] = {}
        if self.manifest_path.exists():
            payload = json.loads(self.manifest_path.read_text())
            self.results = {item["result_id"]: ResultRecord(**item) for item in payload}

    def create_result(self, job_id: str, task_id: str, filename: str) -> ResultRecord:
        record = ResultRecord(str(uuid.uuid4()), job_id, task_id, filename)
        self.results[record.result_id] = record
        return record

    def save_manifest(self) -> None:
        self.manifest_path.write_text(json.dumps([asdict(item) for item in self.results.values()], indent=2))
```

```python
# convertparty/jobs.py
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
import json
import uuid


class TaskStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class Task:
    task_id: str
    source_name: str
    status: TaskStatus = TaskStatus.PENDING
    error: str = ""


@dataclass
class Job:
    job_id: str
    output_format: str
    tasks: list[Task] = field(default_factory=list)


class JobStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "jobs.json"
        self.jobs: dict[str, Job] = {}
        if self.path.exists():
            payload = json.loads(self.path.read_text())
            for item in payload:
                item["tasks"] = [Task(task_id=t["task_id"], source_name=t["source_name"], status=TaskStatus(t["status"]), error=t["error"]) for t in item["tasks"]]
                job = Job(**item)
                self.jobs[job.job_id] = job

    def create_job(self, source_names: list[str], output_format: str) -> Job:
        job = Job(str(uuid.uuid4()), output_format, [Task(str(uuid.uuid4()), name) for name in source_names])
        self.jobs[job.job_id] = job
        self.save()
        return job

    def reconcile_restart(self) -> None:
        for job in self.jobs.values():
            for task in job.tasks:
                if task.status is TaskStatus.RUNNING:
                    task.status = TaskStatus.FAILED
                    task.error = "convertparty restarted while this task was running"
        self.save()

    def save(self) -> None:
        payload = []
        for job in self.jobs.values():
            data = asdict(job)
            for task in data["tasks"]:
                task["status"] = task["status"].value
            payload.append(data)
        self.path.write_text(json.dumps(payload, indent=2))
```

- [ ] **Step 4: Run the storage and queue tests**

Run: `python -m pytest tests/test_storage.py tests/test_jobs.py -v`
Expected: PASS

- [ ] **Step 5: Commit the core storage and job work**

```bash
git add convertparty/storage.py convertparty/jobs.py tests/test_storage.py tests/test_jobs.py
git commit -m "feat: add persisted storage and job queue models"
```

## Task 4: Add The Route Registry And Adapter Interface

**Files:**
- Create: `convertparty/registry.py`
- Create: `convertparty/adapters/__init__.py`
- Create: `convertparty/adapters/common.py`
- Create: `tests/test_registry.py`

- [ ] **Step 1: Write failing route-resolution tests**

```python
# tests/test_registry.py
from convertparty.registry import RouteRegistry


def test_registry_resolves_audio_route_to_ffmpeg():
    registry = RouteRegistry.default()
    route = registry.resolve("demo.mp3", "flac")
    assert route.adapter_name == "ffmpeg"
    assert route.domain == "audio"


def test_registry_rejects_unknown_pair():
    registry = RouteRegistry.default()
    assert registry.resolve("demo.xyz", "pdf") is None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_registry.py -v`
Expected: FAIL with missing `RouteRegistry`

- [ ] **Step 3: Implement the registry and adapter protocol**

```python
# convertparty/adapters/common.py
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Route:
    domain: str
    adapter_name: str
    input_exts: tuple[str, ...]
    output_ext: str


@dataclass
class ConversionRequest:
    source_path: Path
    dest_path: Path
    output_ext: str


class AdapterError(RuntimeError):
    pass
```

```python
# convertparty/registry.py
from dataclasses import dataclass
from pathlib import Path

from convertparty.adapters.common import Route


@dataclass
class RouteRegistry:
    routes: list[Route]

    @classmethod
    def default(cls) -> "RouteRegistry":
        return cls(
            routes=[
                Route("audio", "ffmpeg", ("mp3", "wav", "flac", "ogg", "opus", "m4a"), "flac"),
                Route("audio", "ffmpeg", ("mp3", "wav", "flac", "ogg", "opus", "m4a"), "mp3"),
                Route("video", "ffmpeg", ("mp4", "mkv", "mov", "avi", "webm"), "mp4"),
                Route("image", "imagemagick", ("png", "jpg", "jpeg", "webp", "gif", "tiff"), "png"),
                Route("document", "libreoffice", ("docx", "odt", "pptx", "xlsx"), "pdf"),
                Route("document", "pandoc", ("md", "html", "txt", "epub"), "pdf"),
            ]
        )

    def resolve(self, source_name: str, output_ext: str) -> Route | None:
        source_ext = Path(source_name).suffix.lstrip(".").lower()
        for route in self.routes:
            if source_ext in route.input_exts and output_ext == route.output_ext:
                return route
        return None
```

- [ ] **Step 4: Run the registry tests**

Run: `python -m pytest tests/test_registry.py -v`
Expected: PASS

- [ ] **Step 5: Commit the route registry**

```bash
git add convertparty/registry.py convertparty/adapters/__init__.py convertparty/adapters/common.py tests/test_registry.py
git commit -m "feat: add conversion route registry"
```

## Task 5: Implement FFmpeg Conversion Execution

**Files:**
- Create: `convertparty/adapters/ffmpeg.py`
- Create: `convertparty/convert.py`
- Create: `tests/test_ffmpeg_adapter.py`

- [ ] **Step 1: Write failing FFmpeg command tests**

```python
# tests/test_ffmpeg_adapter.py
from pathlib import Path

from convertparty.adapters.ffmpeg import build_ffmpeg_command


def test_build_ffmpeg_command_for_audio_conversion(tmp_path: Path):
    cmd = build_ffmpeg_command(tmp_path / "demo.wav", tmp_path / "demo.mp3")
    assert cmd[:4] == ["ffmpeg", "-y", "-i", str(tmp_path / "demo.wav")]
    assert cmd[-1] == str(tmp_path / "demo.mp3")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_ffmpeg_adapter.py -v`
Expected: FAIL with missing `build_ffmpeg_command`

- [ ] **Step 3: Implement the FFmpeg adapter and converter orchestration**

```python
# convertparty/adapters/ffmpeg.py
from pathlib import Path


def build_ffmpeg_command(source: Path, dest: Path) -> list[str]:
    return ["ffmpeg", "-y", "-i", str(source), str(dest)]
```

```python
# convertparty/convert.py
from pathlib import Path
import subprocess

from convertparty.adapters.ffmpeg import build_ffmpeg_command
from convertparty.adapters.common import AdapterError
from convertparty.registry import RouteRegistry


class Converter:
    def __init__(self, registry: RouteRegistry):
        self.registry = registry

    def convert(self, source_name: str, source_path: Path, output_ext: str, dest_path: Path) -> None:
        route = self.registry.resolve(source_name, output_ext)
        if route is None:
            raise AdapterError(f"unsupported conversion: {source_name} -> {output_ext}")
        if route.adapter_name != "ffmpeg":
            raise AdapterError(f"adapter not implemented yet: {route.adapter_name}")
        subprocess.run(build_ffmpeg_command(source_path, dest_path), check=True)
```

- [ ] **Step 4: Run the FFmpeg adapter tests**

Run: `python -m pytest tests/test_ffmpeg_adapter.py -v`
Expected: PASS

- [ ] **Step 5: Commit the FFmpeg path**

```bash
git add convertparty/adapters/ffmpeg.py convertparty/convert.py tests/test_ffmpeg_adapter.py
git commit -m "feat: add ffmpeg conversion path"
```

## Task 6: Implement Image And Document Adapters

**Files:**
- Create: `convertparty/adapters/imagemagick.py`
- Create: `convertparty/adapters/pandoc.py`
- Create: `convertparty/adapters/libreoffice.py`
- Create: `convertparty/adapters/archive.py`
- Modify: `convertparty/convert.py`
- Create: `tests/test_document_adapters.py`

- [ ] **Step 1: Write failing tests for command construction across non-ffmpeg adapters**

```python
# tests/test_document_adapters.py
from pathlib import Path

from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.libreoffice import build_soffice_command
from convertparty.adapters.pandoc import build_pandoc_command


def test_build_magick_command(tmp_path: Path):
    cmd = build_magick_command(tmp_path / "demo.webp", tmp_path / "demo.png")
    assert cmd == ["magick", str(tmp_path / "demo.webp"), str(tmp_path / "demo.png")]


def test_build_pandoc_command(tmp_path: Path):
    cmd = build_pandoc_command(tmp_path / "demo.md", tmp_path / "demo.pdf")
    assert cmd[-2:] == ["-o", str(tmp_path / "demo.pdf")]


def test_build_soffice_command(tmp_path: Path):
    cmd = build_soffice_command(tmp_path / "demo.docx", tmp_path)
    assert "--convert-to" in cmd
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_document_adapters.py -v`
Expected: FAIL with missing adapter modules

- [ ] **Step 3: Implement the remaining adapter wrappers**

```python
# convertparty/adapters/imagemagick.py
from pathlib import Path


def build_magick_command(source: Path, dest: Path) -> list[str]:
    return ["magick", str(source), str(dest)]
```

```python
# convertparty/adapters/pandoc.py
from pathlib import Path


def build_pandoc_command(source: Path, dest: Path) -> list[str]:
    return ["pandoc", str(source), "-o", str(dest)]
```

```python
# convertparty/adapters/libreoffice.py
from pathlib import Path


def build_soffice_command(source: Path, out_dir: Path) -> list[str]:
    return ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(source)]
```

```python
# convertparty/adapters/archive.py
from pathlib import Path


def build_7z_command(source: Path, dest: Path) -> list[str]:
    return ["7z", "a", str(dest), str(source)]
```

- [ ] **Step 4: Extend `Converter.convert()` to dispatch all v1 adapters**

```python
# convertparty/convert.py
from convertparty.adapters.archive import build_7z_command
from convertparty.adapters.imagemagick import build_magick_command
from convertparty.adapters.libreoffice import build_soffice_command
from convertparty.adapters.pandoc import build_pandoc_command

# inside Converter.convert()
if route.adapter_name == "imagemagick":
    subprocess.run(build_magick_command(source_path, dest_path), check=True)
    return
if route.adapter_name == "pandoc":
    subprocess.run(build_pandoc_command(source_path, dest_path), check=True)
    return
if route.adapter_name == "libreoffice":
    subprocess.run(build_soffice_command(source_path, dest_path.parent), check=True)
    return
if route.adapter_name == "archive":
    subprocess.run(build_7z_command(source_path, dest_path), check=True)
    return
```

- [ ] **Step 5: Run the document adapter tests**

Run: `python -m pytest tests/test_document_adapters.py -v`
Expected: PASS

- [ ] **Step 6: Commit the non-ffmpeg adapters**

```bash
git add convertparty/adapters/imagemagick.py convertparty/adapters/pandoc.py convertparty/adapters/libreoffice.py convertparty/adapters/archive.py convertparty/convert.py tests/test_document_adapters.py
git commit -m "feat: add image and document adapters"
```

## Task 7: Build The Web App And Copyparty-Style UI Shell

**Files:**
- Create: `convertparty/app.py`
- Create: `convertparty/web.py`
- Create: `convertparty/ui/templates/base.html`
- Create: `convertparty/ui/templates/dashboard.html`
- Create: `convertparty/ui/templates/job.html`
- Create: `convertparty/ui/static/ui.css`
- Create: `convertparty/ui/static/dashboard.css`
- Create: `convertparty/ui/static/app.js`
- Create: `tests/test_web.py`

- [ ] **Step 1: Write failing route tests for dashboard and job pages**

```python
# tests/test_web.py
from convertparty.app import create_app


def test_dashboard_page_renders(client):
    app = create_app()
    response = client.get("/")
    assert response.status_code == 200
    assert b"convertparty" in response.data


def test_missing_job_returns_404(client):
    app = create_app()
    response = client.get("/jobs/does-not-exist")
    assert response.status_code == 404
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_web.py -v`
Expected: FAIL with missing `create_app`

- [ ] **Step 3: Implement the app factory and web routes**

```python
# convertparty/app.py
from pathlib import Path

from convertparty.convert import Converter
from convertparty.jobs import JobStore
from convertparty.registry import RouteRegistry
from convertparty.storage import Storage
from convertparty.web import build_web_app


def create_app(state_dir: Path | None = None):
    root = state_dir or Path("runtime")
    storage = Storage(root / "storage")
    jobs = JobStore(root / "jobs")
    converter = Converter(RouteRegistry.default())
    return build_web_app(storage=storage, jobs=jobs, converter=converter)
```

```python
# convertparty/web.py
from jinja2 import Environment, FileSystemLoader, select_autoescape
from werkzeug.exceptions import NotFound
from werkzeug.routing import Map, Rule
from werkzeug.wrappers import Request, Response


def build_web_app(storage, jobs, converter):
    env = Environment(
        loader=FileSystemLoader("convertparty/ui/templates"),
        autoescape=select_autoescape(),
    )
    url_map = Map([Rule("/", endpoint="dashboard"), Rule("/jobs/<job_id>", endpoint="job")])

    @Request.application
    def app(request: Request) -> Response:
        adapter = url_map.bind_to_environ(request.environ)
        endpoint, values = adapter.match()
        if endpoint == "dashboard":
            template = env.get_template("dashboard.html")
            return Response(template.render(jobs=jobs.jobs.values()), mimetype="text/html")
        if endpoint == "job":
            job = jobs.jobs.get(values["job_id"])
            if job is None:
                raise NotFound()
            template = env.get_template("job.html")
            return Response(template.render(job=job), mimetype="text/html")
        raise NotFound()

    return app
```

- [ ] **Step 4: Create the HTML and CSS shell modeled after `copyparty`**

```html
<!-- convertparty/ui/templates/base.html -->
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{% block title %}convertparty{% endblock %}</title>
  <meta name="viewport" content="width=device-width, initial-scale=0.8">
  <link rel="stylesheet" href="/static/ui.css">
  <link rel="stylesheet" href="/static/dashboard.css">
</head>
<body>
  <div id="wrap">
    {% block body %}{% endblock %}
  </div>
</body>
</html>
```

```css
/* convertparty/ui/static/ui.css */
:root {
  --font-main: sans-serif;
  --font-mono: "scp";
  --fg: #ccc;
  --fg-max: #fff;
  --bg-u2: #2b2b2b;
  --bg-u5: #444;
}
html.y {
  --fg: #222;
  --fg-max: #000;
  --bg-u2: #f7f7f7;
  --bg-u5: #ccc;
}
```

```css
/* convertparty/ui/static/dashboard.css */
html {
  color: #333;
  background: #f7f7f7;
  font-family: var(--font-main), sans-serif;
}
#wrap {
  max-width: 40em;
  margin: 2em auto;
  padding: 0 1em 3em 1em;
}
h1 {
  border-bottom: 1px solid #ccc;
  font-weight: normal;
}
```

- [ ] **Step 5: Run the web route tests**

Run: `python -m pytest tests/test_web.py -v`
Expected: PASS

- [ ] **Step 6: Commit the web shell**

```bash
git add convertparty/app.py convertparty/web.py convertparty/ui/templates/base.html convertparty/ui/templates/dashboard.html convertparty/ui/templates/job.html convertparty/ui/static/ui.css convertparty/ui/static/dashboard.css convertparty/ui/static/app.js tests/test_web.py
git commit -m "feat: add web shell and copyparty-style UI"
```

## Task 8: Implement Upload Submission, Per-File Execution, And Result Downloads

**Files:**
- Modify: `convertparty/web.py`
- Modify: `convertparty/app.py`
- Modify: `convertparty/jobs.py`
- Modify: `convertparty/storage.py`
- Modify: `convertparty/ui/templates/dashboard.html`
- Modify: `convertparty/ui/templates/job.html`
- Modify: `convertparty/ui/static/app.js`
- Test: `tests/test_web.py`

- [ ] **Step 1: Write failing integration tests for uploads and downloads**

```python
# tests/test_web.py
from io import BytesIO


def test_upload_creates_job_and_redirects(client):
    response = client.post(
        "/jobs",
        data={"output_format": "mp3", "files": (BytesIO(b"fake-wave"), "demo.wav")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert "/jobs/" in response.headers["Location"]
```

```python
# tests/test_web.py
def test_result_download_marks_record_downloaded(client, storage):
    record = storage.create_result("job-1", "task-1", "demo.mp3")
    response = client.get(f"/results/{record.result_id}")
    assert response.status_code == 200
    assert storage.results[record.result_id].downloaded is True
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_web.py -v`
Expected: FAIL with missing `/jobs` and `/results/<id>` routes

- [ ] **Step 3: Add upload, execution, polling, and download routes**

```python
# convertparty/web.py
Rule("/jobs", endpoint="create_job", methods=["POST"]),
Rule("/jobs/<job_id>/status", endpoint="job_status"),
Rule("/results/<result_id>", endpoint="result_download"),
```

```python
# convertparty/web.py
if endpoint == "create_job":
    upload_files = request.files.getlist("files")
    output_format = request.form["output_format"]
    job = jobs.create_job([item.filename for item in upload_files], output_format)
    return Response("", status=302, headers={"Location": f"/jobs/{job.job_id}"})
```

```python
# convertparty/ui/templates/dashboard.html
{% extends "base.html" %}
{% block body %}
<h1>convertparty</h1>
<form method="post" action="/jobs" enctype="multipart/form-data">
  <input type="file" name="files" multiple>
  <select name="output_format">
    <option value="mp3">mp3</option>
    <option value="flac">flac</option>
    <option value="pdf">pdf</option>
    <option value="png">png</option>
  </select>
  <button type="submit">convert</button>
</form>
{% endblock %}
```

- [ ] **Step 4: Update the job page for per-file statuses and result links**

```html
<!-- convertparty/ui/templates/job.html -->
{% extends "base.html" %}
{% block body %}
<h1>job {{ job.job_id }}</h1>
<ul>
  {% for task in job.tasks %}
  <li data-task-id="{{ task.task_id }}">{{ task.source_name }} - {{ task.status.value }}</li>
  {% endfor %}
</ul>
{% endblock %}
```

```javascript
// convertparty/ui/static/app.js
async function pollJob(jobId) {
  const response = await fetch(`/jobs/${jobId}/status`);
  if (!response.ok) return;
  const payload = await response.json();
  console.log(payload);
}
```

- [ ] **Step 5: Run the web integration tests**

Run: `python -m pytest tests/test_web.py -v`
Expected: PASS

- [ ] **Step 6: Commit the upload and download flow**

```bash
git add convertparty/web.py convertparty/app.py convertparty/jobs.py convertparty/storage.py convertparty/ui/templates/dashboard.html convertparty/ui/templates/job.html convertparty/ui/static/app.js tests/test_web.py
git commit -m "feat: add upload flow and result downloads"
```

## Task 9: Add Restart Reconciliation, Download Cleanup, And Result Zip Bundles

**Files:**
- Modify: `convertparty/jobs.py`
- Modify: `convertparty/storage.py`
- Modify: `convertparty/web.py`
- Create: `tests/test_jobs.py`
- Create: `tests/test_storage.py`

- [ ] **Step 1: Write failing tests for completed-result persistence and post-download cleanup**

```python
# tests/test_storage.py
def test_mark_downloaded_removes_file_after_success(tmp_path):
    storage = Storage(tmp_path)
    record = storage.create_result("job-1", "task-1", "demo.mp3")
    output = tmp_path / "outputs" / "demo.mp3"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(b"demo")
    storage.mark_downloaded(record.result_id, output)
    assert storage.results[record.result_id].downloaded is True
    assert not output.exists()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_storage.py tests/test_jobs.py -v`
Expected: FAIL with missing `mark_downloaded` and zip bundle handling

- [ ] **Step 3: Implement cleanup semantics and batch zip generation**

```python
# convertparty/storage.py
def mark_downloaded(self, result_id: str, output_path: Path) -> None:
    record = self.results[result_id]
    record.downloaded = True
    if output_path.exists():
        output_path.unlink()
    self.save_manifest()
```

```python
# convertparty/web.py
if endpoint == "result_download":
    record = storage.results[values["result_id"]]
    response = send_file(record.filename)
    storage.mark_downloaded(record.result_id, Path(record.filename))
    return response
```

- [ ] **Step 4: Run restart and cleanup tests**

Run: `python -m pytest tests/test_storage.py tests/test_jobs.py tests/test_web.py -v`
Expected: PASS

- [ ] **Step 5: Commit restart reconciliation and cleanup behavior**

```bash
git add convertparty/jobs.py convertparty/storage.py convertparty/web.py tests/test_storage.py tests/test_jobs.py tests/test_web.py
git commit -m "feat: reconcile restarts and clean up delivered outputs"
```

## Task 10: Build The Linux Tool Bundle And SFX Artifact

**Files:**
- Create: `scripts/stage_tools.sh`
- Create: `scripts/build_sfx.py`
- Modify: `convertparty/main.py`
- Create: `tests/test_main.py`

- [ ] **Step 1: Write failing tests for bundled tool preference**

```python
# tests/test_main.py
from pathlib import Path

from convertparty.main import prefer_bundled_tools, format_startup_banner


def test_prefer_bundled_tools_prepends_bundle_bin(tmp_path: Path):
    env = prefer_bundled_tools(tmp_path / "bundle")
    assert env["PATH"].split(":")[0] == str(tmp_path / "bundle" / "bin")


def test_sfx_banner_keeps_copyparty_like_structure(tmp_path: Path):
    banner = format_startup_banner(
        version="0.1.0",
        python_desc="CPython 3.12",
        state_dir=tmp_path / "state",
        bundle_dir=tmp_path / "bundle",
        tool_status={"ffmpeg": "ok", "magick": "ok", "pandoc": "ok", "soffice": "ok", "7z": "ok"},
    )
    assert banner.splitlines()[0].startswith("[SFX]")
    assert "tools:" in banner
    assert "state dir:" in banner
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_main.py::test_prefer_bundled_tools_prepends_bundle_bin -v`
Expected: FAIL with missing `prefer_bundled_tools`

- [ ] **Step 3: Implement tool staging and the `sfx` builder**

```bash
# scripts/stage_tools.sh
#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="$ROOT/build/tools/linux-x86_64/bin"
mkdir -p "$TOOLS"
cp /usr/bin/ffmpeg "$TOOLS/ffmpeg"
cp /usr/bin/magick "$TOOLS/magick"
cp /usr/bin/pandoc "$TOOLS/pandoc"
cp /usr/bin/7z "$TOOLS/7z"
```

```python
# scripts/build_sfx.py
from pathlib import Path
import base64
import tarfile


def build_sfx() -> None:
    root = Path(__file__).resolve().parents[1]
    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    payload = dist / "payload.tar.gz"
    with tarfile.open(payload, "w:gz") as tf:
        tf.add(root / "convertparty", arcname="convertparty")
        tf.add(root / "pyproject.toml", arcname="pyproject.toml")
        tf.add(root / "build" / "tools", arcname="tools")
    blob = base64.b64encode(payload.read_bytes()).decode("ascii")
    target = dist / "convertparty-sfx.py"
    target.write_text(
        "import os, sys\\n"
        "print('[SFX]    this is: convertparty 0.1.0')\\n"
        "print(f'[SFX] archive is: {os.path.abspath(sys.argv[0])}')\\n"
        "print(f'[SFX] python bin: {sys.executable}')\\n"
        f"PAYLOAD = '''{blob}'''\\n"
    )
```

```python
# convertparty/main.py
def prefer_bundled_tools(bundle_root: Path) -> dict[str, str]:
    env = dict(os.environ)
    bin_dir = bundle_root / "bin"
    env["PATH"] = f"{bin_dir}:{env.get('PATH', '')}"
    return env
```

- [ ] **Step 4: Run the packaging tests and build the artifact**

Run: `python -m pytest tests/test_main.py -v`
Expected: PASS

Run: `bash scripts/stage_tools.sh && python scripts/build_sfx.py`
Expected: Creates `dist/convertparty-sfx.py`
Expected additionally: the generated launcher contains explicit `[SFX]` startup diagnostics before the app handoff

- [ ] **Step 5: Commit the packaging pipeline**

```bash
git add scripts/stage_tools.sh scripts/build_sfx.py convertparty/main.py tests/test_main.py
git commit -m "feat: add linux tool bundle and sfx builder"
```

## Task 11: Verify The End-To-End Appliance Flow

**Files:**
- Modify: `README.md`
- Create: `tests/fixtures/README.md`

- [ ] **Step 1: Write the final smoke test checklist into the repo docs**

```md
# README.md

## Smoke Test

```bash
python -m pytest
python -m convertparty.main --host 127.0.0.1 --port 3923 --qr
```
```

- [ ] **Step 2: Run the full test suite**

Run: `python -m pytest -v`
Expected: PASS

- [ ] **Step 3: Run the app manually and verify the appliance workflow**

Run: `python -m convertparty.main --host 127.0.0.1 --port 3923 --qr`
Expected:
- Terminal prints a compact `copyparty`-like startup banner rather than a bare one-line server message
- Terminal prints `available @ http://127.0.0.1:3923/`
- Terminal shows a QR block when `--qr` is set
- Terminal includes a visible bundled-tool status summary
- Opening the URL shows the conversion dashboard
- Uploading multiple loose files redirects to a job page

- [ ] **Step 4: Build and smoke-test the `sfx` artifact**

Run: `bash scripts/stage_tools.sh && python scripts/build_sfx.py`
Expected: `dist/convertparty-sfx.py`

Run: `python dist/convertparty-sfx.py --host 127.0.0.1 --port 3923`
Expected:
- The launcher prints `[SFX]` diagnostics before boot
- The runtime prints a compact banner, interface list, and tool summary
- The extracted appliance boots and serves the dashboard

- [ ] **Step 5: Commit the verification docs**

```bash
git add README.md tests/fixtures/README.md
git commit -m "docs: add verification checklist"
```

## Self-Review Notes

### Spec Coverage

- Website-only dashboard: covered by Tasks 7 and 8
- Batch loose-file uploads: covered by Task 8
- Result persistence and restart rules: covered by Tasks 3 and 9
- Bundled tool adapters: covered by Tasks 4, 5, 6, and 10
- Copyparty-style startup and theming: covered by Tasks 2 and 7
- Linux-first `sfx`: covered by Task 10
- Long-term Python portability posture: supported by Task 1 bootstrapping and Task 10 bundled-tool path control

### Placeholder Scan

- No `TBD`, `TODO`, or “implement later” placeholders remain in tasks
- Every task lists file paths, commands, and concrete code snippets

### Type Consistency

- `JobStore`, `Storage`, `RouteRegistry`, `Converter`, and adapter builder names are used consistently across tasks
- `TaskStatus` enum values are stable across queue and restart tasks
