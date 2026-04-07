from __future__ import annotations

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
