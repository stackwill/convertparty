from __future__ import annotations

from convertparty.storage import Storage


def test_storage_persists_completed_outputs(tmp_path):
    storage = Storage(tmp_path)
    record = storage.create_result(job_id="job-1", task_id="task-1", filename="demo.mp3")
    storage.save_manifest()
    restored = Storage(tmp_path)
    assert restored.results[record.result_id].filename == "demo.mp3"


def test_mark_downloaded_removes_file_after_success(tmp_path):
    storage = Storage(tmp_path)
    output = tmp_path / "outputs" / "demo.mp3"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(b"demo")
    record = storage.create_result("job-1", "task-1", "demo.mp3", stored_path=output)
    storage.mark_downloaded(record.result_id, output)
    assert storage.results[record.result_id].downloaded is True
    assert not output.exists()


def test_output_path_strips_compound_archive_suffix(tmp_path):
    storage = Storage(tmp_path)
    output = storage.output_path("job-1", "task-1", "bundle.tar.gz", "zip")
    assert output.name == "task-1-bundle.zip"
