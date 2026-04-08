from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
import json
import shutil
import uuid


@dataclass
class ResultRecord:
    result_id: str
    job_id: str
    task_id: str
    filename: str
    stored_path: str
    downloaded: bool = False


class Storage:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.upload_root = self.root / "uploads"
        self.output_root = self.root / "outputs"
        self.upload_root.mkdir(exist_ok=True)
        self.output_root.mkdir(exist_ok=True)
        self.manifest_path = self.root / "results.json"
        self.results: dict[str, ResultRecord] = {}
        self._load_manifest()

    def _load_manifest(self) -> None:
        if not self.manifest_path.exists():
            return
        payload = json.loads(self.manifest_path.read_text())
        self.results = {item["result_id"]: ResultRecord(**item) for item in payload}

    def save_manifest(self) -> None:
        payload = [asdict(item) for item in self.results.values()]
        self.manifest_path.write_text(json.dumps(payload, indent=2))

    def save_upload(self, job_id: str, task_id: str, source_name: str, data: bytes) -> Path:
        path = self.upload_path(job_id, task_id, source_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def upload_path(self, job_id: str, task_id: str, source_name: str) -> Path:
        safe_name = Path(source_name).name
        return self.upload_root / job_id / f"{task_id}-{safe_name}"

    def output_path(self, job_id: str, task_id: str, source_name: str, output_ext: str) -> Path:
        stem = self._source_stem(source_name)
        filename = f"{stem}.{output_ext.lstrip('.')}"
        return self.output_root / job_id / f"{task_id}-{filename}"

    def _source_stem(self, source_name: str) -> str:
        name = Path(source_name).name
        lowered = name.lower()
        for suffix in (".tar.gz", ".tar.xz", ".tar.bz2", ".tar.zst"):
            if lowered.endswith(suffix):
                return name[: -len(suffix)]
        stem = Path(source_name).stem
        return stem or "output"

    def create_result(self, job_id: str, task_id: str, filename: str, stored_path: Path | None = None) -> ResultRecord:
        if stored_path is None:
            stored_path = self.output_root / filename
        record = ResultRecord(
            result_id=str(uuid.uuid4()),
            job_id=job_id,
            task_id=task_id,
            filename=filename,
            stored_path=str(stored_path),
        )
        self.results[record.result_id] = record
        self.save_manifest()
        return record

    def get_result_path(self, result_id: str) -> Path:
        return Path(self.results[result_id].stored_path)

    def mark_downloaded(self, result_id: str, output_path: Path | None = None) -> None:
        record = self.results[result_id]
        record.downloaded = True
        target = output_path or Path(record.stored_path)
        if target.exists():
            target.unlink()
        self.save_manifest()

    def delete_result(self, result_id: str) -> bool:
        record = self.results.pop(result_id, None)
        if record is None:
            return False
        target = Path(record.stored_path)
        if target.exists():
            target.unlink()
        self.save_manifest()
        return True

    def cleanup_job(self, job_id: str) -> None:
        shutil.rmtree(self.upload_root / job_id, ignore_errors=True)
