from __future__ import annotations

from pathlib import Path

from convertparty.convert import Converter
from convertparty.jobs import JobQueue, JobStore
from convertparty.registry import RouteRegistry
from convertparty.storage import Storage
from convertparty.web import build_web_app


def create_app(
    state_dir: Path | None = None,
    *,
    converter: Converter | None = None,
    start_workers: bool = True,
    bundle_dir: Path | None = None,
):
    root = Path(state_dir) if state_dir is not None else Path("runtime")
    root.mkdir(parents=True, exist_ok=True)
    storage = Storage(root / "storage")
    jobs = JobStore(root / "jobs")
    jobs.reconcile_restart()
    registry = RouteRegistry.default()
    converter = converter or Converter(registry)
    queue = JobQueue(jobs, storage, converter) if start_workers else None
    app = build_web_app(storage=storage, jobs=jobs, converter=converter, queue=queue)
    app.state_dir = root
    app.bundle_dir = bundle_dir
    return app
