from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from queue import Queue
from threading import Lock, Thread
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
    result_id: str = ""
    output_filename: str = ""


@dataclass
class Job:
    job_id: str
    output_format: str
    conversion_options: dict[str, str] = field(default_factory=dict)
    tasks: list[Task] = field(default_factory=list)

    @property
    def is_complete(self) -> bool:
        return all(task.status in {TaskStatus.COMPLETE, TaskStatus.FAILED} for task in self.tasks)

    @property
    def completed_results(self) -> list[Task]:
        return [task for task in self.tasks if task.status is TaskStatus.COMPLETE and task.result_id]


class JobStore:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "jobs.json"
        self.jobs: dict[str, Job] = {}
        self._lock = Lock()
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        payload = json.loads(self.path.read_text())
        for item in payload:
            tasks = [
                Task(
                    task_id=task["task_id"],
                    source_name=task["source_name"],
                    status=TaskStatus(task["status"]),
                    error=task.get("error", ""),
                    result_id=task.get("result_id", ""),
                    output_filename=task.get("output_filename", ""),
                )
                for task in item["tasks"]
            ]
            job = Job(
                job_id=item["job_id"],
                output_format=item["output_format"],
                conversion_options=item.get("conversion_options", {}),
                tasks=tasks,
            )
            self.jobs[job.job_id] = job

    def save(self) -> None:
        with self._lock:
            payload = []
            for job in self.jobs.values():
                data = asdict(job)
                for task in data["tasks"]:
                    task["status"] = task["status"].value
                payload.append(data)
            self.path.write_text(json.dumps(payload, indent=2))

    def create_job(
        self,
        source_names: list[str],
        output_format: str,
        *,
        conversion_options: dict[str, str] | None = None,
    ) -> Job:
        job = Job(
            job_id=str(uuid.uuid4()),
            output_format=output_format,
            conversion_options=dict(conversion_options or {}),
            tasks=[Task(task_id=str(uuid.uuid4()), source_name=name) for name in source_names],
        )
        self.jobs[job.job_id] = job
        self.save()
        return job

    def get_task(self, job_id: str, task_id: str) -> Task:
        job = self.jobs[job_id]
        for task in job.tasks:
            if task.task_id == task_id:
                return task
        raise KeyError(task_id)

    def mark_running(self, job_id: str, task_id: str) -> None:
        task = self.get_task(job_id, task_id)
        task.status = TaskStatus.RUNNING
        task.error = ""
        self.save()

    def mark_complete(self, job_id: str, task_id: str, *, result_id: str, output_filename: str) -> None:
        task = self.get_task(job_id, task_id)
        task.status = TaskStatus.COMPLETE
        task.result_id = result_id
        task.output_filename = output_filename
        self.save()

    def mark_failed(self, job_id: str, task_id: str, error: str) -> None:
        task = self.get_task(job_id, task_id)
        task.status = TaskStatus.FAILED
        task.error = error
        self.save()

    def reconcile_restart(self) -> None:
        dirty = False
        for job in self.jobs.values():
            for task in job.tasks:
                if task.status in {TaskStatus.PENDING, TaskStatus.RUNNING}:
                    task.status = TaskStatus.FAILED
                    task.error = "convertparty restarted while this task was active"
                    dirty = True
        if dirty:
            self.save()


@dataclass(frozen=True)
class QueueItem:
    job_id: str
    task_id: str
    source_path: Path
    source_name: str
    output_format: str
    conversion_options: dict[str, str] = field(default_factory=dict)


class JobQueue:
    def __init__(self, jobs: JobStore, storage, converter, workers: int = 1):
        self.jobs = jobs
        self.storage = storage
        self.converter = converter
        self.queue: Queue[QueueItem | None] = Queue()
        self._threads = [
            Thread(target=self._worker, name=f"convertparty-worker-{idx}", daemon=True)
            for idx in range(workers)
        ]
        for thread in self._threads:
            thread.start()

    def enqueue(self, item: QueueItem) -> None:
        self.queue.put(item)

    def _worker(self) -> None:
        while True:
            item = self.queue.get()
            if item is None:
                self.queue.task_done()
                return
            try:
                self.jobs.mark_running(item.job_id, item.task_id)
                dest_path = self.storage.output_path(
                    item.job_id,
                    item.task_id,
                    item.source_name,
                    item.output_format,
                )
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                actual_path = self.converter.convert(
                    source_name=item.source_name,
                    source_path=item.source_path,
                    output_ext=item.output_format,
                    dest_path=dest_path,
                    conversion_options=item.conversion_options,
                )
                result = self.storage.create_result(
                    job_id=item.job_id,
                    task_id=item.task_id,
                    filename=actual_path.name.removeprefix(f"{item.task_id}-"),
                    stored_path=actual_path,
                )
                self.jobs.mark_complete(
                    item.job_id,
                    item.task_id,
                    result_id=result.result_id,
                    output_filename=result.filename,
                )
            except Exception as exc:  # pragma: no cover - defensive worker barrier
                self.jobs.mark_failed(item.job_id, item.task_id, str(exc))
            finally:
                self.queue.task_done()
