from __future__ import annotations

from io import BytesIO


def test_dashboard_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"convertparty" in response.data
    assert b"supported routes" in response.data
    assert b"conversion-option-matrix" in response.data
    assert b"send msg to srv log" in response.data
    assert b"Bulk conversion appliance" not in response.data


def test_dashboard_breadcrumb_tracks_selected_page_view(client):
    response = client.get("/?view=queue")
    assert response.status_code == 200
    assert b"active jobs" in response.data


def test_job_breadcrumb_tracks_selected_page_view(client, app):
    job = app.jobs.create_job(["demo.wav"], "mp3")
    response = client.get(f"/jobs/{job.job_id}?view=results")
    assert response.status_code == 200
    assert b"downloads" in response.data


def test_missing_job_returns_404(client):
    response = client.get("/jobs/does-not-exist")
    assert response.status_code == 404


def test_favicon_is_served(client):
    response = client.get("/favicon.ico")
    assert response.status_code == 200
    assert response.mimetype == "image/x-icon"
    assert len(response.data) > 0


def test_upload_creates_job_and_redirects(client):
    response = client.post(
        "/jobs",
        data={"output_format": "mp3", "files": (BytesIO(b"fake-wave"), "demo.wav")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    assert "/jobs/" in response.headers["Location"]


def test_upload_persists_valid_conversion_options(client, app):
    response = client.post(
        "/jobs",
        data={
            "output_format": "mp3",
            "audio_bitrate": "192k",
            "audio_sample_rate": "44100",
            "files": (BytesIO(b"fake-wave"), "demo.wav"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    job = next(iter(app.jobs.jobs.values()))
    assert job.conversion_options == {
        "audio_bitrate": "192k",
        "audio_sample_rate": "44100",
    }


def test_upload_persists_valid_flac_conversion_options(client, app):
    response = client.post(
        "/jobs",
        data={
            "output_format": "flac",
            "audio_compression_level": "8",
            "audio_sample_rate": "48000",
            "files": (BytesIO(b"fake-wave"), "demo.wav"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    job = next(iter(app.jobs.jobs.values()))
    assert job.conversion_options == {
        "audio_compression_level": "8",
        "audio_sample_rate": "48000",
    }


def test_upload_persists_valid_video_conversion_options(client, app):
    response = client.post(
        "/jobs",
        data={
            "output_format": "webm",
            "video_bitrate": "2M",
            "video_resolution": "720p",
            "files": (BytesIO(b"fake-video"), "clip.mp4"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    job = next(iter(app.jobs.jobs.values()))
    assert job.conversion_options == {
        "video_bitrate": "2M",
        "video_resolution": "720p",
    }


def test_upload_persists_valid_archive_conversion_options(client, app):
    response = client.post(
        "/jobs",
        data={
            "output_format": "7z",
            "archive_compression_level": "9",
            "files": (BytesIO(b"fake-zip"), "sample.zip"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 302
    job = next(iter(app.jobs.jobs.values()))
    assert job.conversion_options == {
        "archive_compression_level": "9",
    }


def test_upload_rejects_invalid_video_conversion_option_value(client):
    response = client.post(
        "/jobs",
        data={
            "output_format": "webm",
            "video_bitrate": "12M",
            "files": (BytesIO(b"fake-video"), "clip.mp4"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"invalid value for bitrate" in response.data


def test_upload_rejects_invalid_archive_conversion_option_value(client):
    response = client.post(
        "/jobs",
        data={
            "output_format": "7z",
            "archive_compression_level": "11",
            "files": (BytesIO(b"fake-zip"), "sample.zip"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"invalid value for compression" in response.data


def test_upload_rejects_invalid_flac_conversion_option_value(client):
    response = client.post(
        "/jobs",
        data={
            "output_format": "flac",
            "audio_compression_level": "11",
            "files": (BytesIO(b"fake-wave"), "demo.wav"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"invalid value for compression" in response.data


def test_upload_rejects_invalid_conversion_option_value(client):
    response = client.post(
        "/jobs",
        data={
            "output_format": "mp3",
            "audio_bitrate": "999k",
            "files": (BytesIO(b"fake-wave"), "demo.wav"),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"invalid value for bitrate" in response.data


def test_upload_rejects_unsupported_output_for_selected_files(client):
    response = client.post(
        "/jobs",
        data={"output_format": "pdf", "files": (BytesIO(b"fake-wave"), "demo.wav")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert b"not available for the selected files" in response.data


def test_server_log_endpoint_accepts_message(client):
    response = client.post(
        "/server-log",
        data={"message": "hello from test"},
        content_type="application/x-www-form-urlencoded",
    )
    assert response.status_code == 200
    assert b'"ok": true' in response.data


def test_server_log_endpoint_rejects_empty_message(client):
    response = client.post(
        "/server-log",
        data={"message": "   "},
        content_type="application/x-www-form-urlencoded",
    )
    assert response.status_code == 400
    assert b"message required" in response.data


def test_result_download_marks_record_downloaded(client, storage):
    output = storage.output_root / "demo.mp3"
    output.write_bytes(b"demo")
    record = storage.create_result("job-1", "task-1", "demo.mp3", stored_path=output)
    response = client.get(f"/results/{record.result_id}")
    assert response.status_code == 200
    assert storage.results[record.result_id].downloaded is True


def test_job_status_exposes_download_url_for_single_result(client, app):
    jobs = app.jobs
    storage = app.storage
    job = jobs.create_job(["demo.md"], "pdf")
    output = storage.output_root / f"{job.job_id}.pdf"
    output.write_bytes(b"%PDF-1.5")
    record = storage.create_result(job.job_id, job.tasks[0].task_id, "demo.pdf", stored_path=output)
    jobs.mark_complete(job.job_id, job.tasks[0].task_id, result_id=record.result_id, output_filename=record.filename)
    response = client.get(f"/jobs/{job.job_id}/status")
    assert response.status_code == 200
    assert record.result_id.encode("utf-8") in response.data
