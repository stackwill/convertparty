from __future__ import annotations

import json
import shutil
import socket
import sys
import time
from io import BytesIO
from pathlib import Path
from urllib.parse import urlencode
from zipfile import ZipFile

from jinja2 import Environment, FileSystemLoader, select_autoescape
from werkzeug.exceptions import NotFound
from werkzeug.middleware.shared_data import SharedDataMiddleware
from werkzeug.routing import Map, Rule
from werkzeug.utils import redirect
from werkzeug.wrappers import Request, Response

from convertparty.conversion_options import build_option_matrix, normalize_submitted_options, schema_for_selection
from convertparty.jobs import QueueItem


def _template_env() -> Environment:
    template_root = Path(__file__).resolve().parent / "ui" / "templates"
    return Environment(
        loader=FileSystemLoader(str(template_root)),
        autoescape=select_autoescape(["html", "xml"]),
    )


def _format_size(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    units = ("K", "M", "G", "T")
    size = float(num_bytes)
    for unit in units:
        size /= 1024.0
        if size < 1024 or unit == units[-1]:
            if size >= 100:
                return f"{size:.0f}{unit}"
            if size >= 10:
                return f"{size:.1f}{unit}"
            return f"{size:.2f}{unit}"
    return f"{num_bytes} B"


def _display_extension(path: Path | str, *, default: str = "-") -> str:
    suffixes = [suffix.lower() for suffix in Path(path).suffixes]
    if not suffixes:
        return default
    if len(suffixes) >= 2 and suffixes[-2:] == [".tar", ".gz"]:
        return "tar.gz"
    if len(suffixes) >= 2 and suffixes[-2:] == [".tar", ".xz"]:
        return "tar.xz"
    if len(suffixes) >= 2 and suffixes[-2:] == [".tar", ".bz2"]:
        return "tar.bz2"
    if len(suffixes) >= 2 and suffixes[-2:] == [".tar", ".zst"]:
        return "tar.zst"
    return suffixes[-1].lstrip(".")


def _task_row_payload(storage, job, task) -> dict[str, str]:
    source_ext = _display_extension(task.source_name)
    output_name = task.output_filename or task.source_name
    output_ext = _display_extension(output_name, default=job.output_format)
    size = "-"
    if task.result_id:
        record = storage.results.get(task.result_id)
        if record is not None:
            output_path = Path(record.stored_path)
            if output_path.exists():
                size = _format_size(output_path.stat().st_size)
    return {
        "task_id": task.task_id,
        "source_name": task.source_name,
        "source_ext": source_ext,
        "status": task.status.value,
        "error": task.error,
        "result_id": task.result_id,
        "output_filename": task.output_filename,
        "output_ext": output_ext,
        "size": size,
    }


def _job_payload(storage, job) -> dict[str, object]:
    completed = [task for task in job.tasks if task.result_id]
    download_url = ""
    if job.is_complete:
        if len(job.tasks) == 1 and len(completed) == 1:
            download_url = f"/results/{completed[0].result_id}"
        elif len(job.tasks) > 1 and len(completed) >= 1:
            download_url = f"/jobs/{job.job_id}/bundle"
    return {
        "job_id": job.job_id,
        "output_format": job.output_format,
        "is_complete": job.is_complete,
        "download_url": download_url,
        "complete_count": len(completed),
        "tasks": [_task_row_payload(storage, job, task) for task in job.tasks],
    }


def _disk_banner(path: Path) -> str:
    usage = shutil.disk_usage(path)
    free_gib = usage.free / (1024**3)
    total_gib = usage.total / (1024**3)
    host = socket.gethostname().split(".")[0] or "convertparty"
    return f"{host} // {free_gib:.0f} GiB free of {total_gib:.0f} GiB"


def _dashboard_rows(storage, jobs, registry) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    ordered_jobs = list(jobs.jobs.values())[::-1]

    for job in [job for job in ordered_jobs if not job.is_complete]:
        rows.append(
            {
                "kind": "job",
                "lead": "-job-",
                "href": f"/jobs/{job.job_id}",
                "name": f"job {job.job_id[:8]} -> {job.output_format}",
                "meta": f"{len(job.tasks)} queued file{'s' if len(job.tasks) != 1 else ''}",
                "size": str(len(job.tasks)),
                "ext": job.output_format,
                "date": "active",
            }
        )

    ready_results = [record for record in reversed(list(storage.results.values())) if not record.downloaded]
    for record in ready_results[:10]:
        rows.append(
            {
                "kind": "result",
                "lead": "-txt-",
                "href": f"/results/{record.result_id}",
                "name": record.filename,
                "meta": f"job {record.job_id[:8]}",
                    "size": _format_size(Path(record.stored_path).stat().st_size) if Path(record.stored_path).exists() else "-",
                "ext": _display_extension(record.filename, default="out"),
                "date": "ready",
            }
        )

    if len(rows) < 8:
        for group in registry.support_overview():
            rows.append(
                {
                    "kind": "route",
                    "lead": "-cfg-",
                    "href": "#tray_routes",
                    "name": f"{group['domain']} conversions",
                    "meta": f"in: {', '.join(group['inputs'])} | out: {', '.join(group['outputs'])}",
                    "size": str(len(group["outputs"])),
                    "ext": "map",
                    "date": "route",
                }
            )

    return rows[:14]


def build_web_app(storage, jobs, converter, queue=None):
    env = _template_env()
    static_root = Path(__file__).resolve().parent / "ui" / "static"
    asset_version = str(int(time.time()))
    registry = converter.registry
    option_matrix = build_option_matrix(registry)
    url_map = Map(
        [
            Rule("/", endpoint="dashboard"),
            Rule("/favicon.ico", endpoint="favicon"),
            Rule("/jobs", endpoint="create_job", methods=["POST"]),
            Rule("/jobs/<job_id>", endpoint="job"),
            Rule("/jobs/<job_id>/status", endpoint="job_status"),
            Rule("/jobs/<job_id>/bundle", endpoint="job_bundle"),
            Rule("/server-log", endpoint="server_log", methods=["POST"]),
            Rule("/results/<result_id>", endpoint="result_download"),
            Rule("/results/<result_id>/delete", endpoint="result_delete", methods=["POST", "DELETE"]),
        ]
    )

    def _dashboard_view(value: str) -> str:
        return value if value in {"upload", "queue", "results", "routes", "log"} else "upload"

    def _job_view(value: str) -> str:
        return value if value in {"job", "results", "log"} else "job"

    def render_dashboard(*, error: str = "", info: str = "", status: int = 200, page_view: str = "upload") -> Response:
        template = env.get_template("dashboard.html")
        ordered_jobs = list(jobs.jobs.values())[::-1]
        ready_results = [record for record in reversed(list(storage.results.values())) if not record.downloaded]
        support_matrix = registry.support_matrix()
        support_sections = registry.support_sections()
        support_stats = registry.support_stats()
        return Response(
            template.render(
                jobs=ordered_jobs,
                active_jobs=[job for job in ordered_jobs if not job.is_complete],
                recent_jobs=[job for job in ordered_jobs if job.is_complete][:8],
                ready_results=ready_results[:8],
                browser_rows=_dashboard_rows(storage, jobs, registry),
                flash_error=error,
                flash_info=info,
                support_matrix=support_matrix,
                support_matrix_json=json.dumps(support_matrix),
                support_sections=support_sections,
                support_stats=support_stats,
                conversion_option_matrix_json=json.dumps(option_matrix),
                support_overview=registry.support_overview(),
                page_view=_dashboard_view(page_view),
                srv_info=_disk_banner(storage.root),
                asset_version=asset_version,
            ),
            mimetype="text/html",
            status=status,
        )

    @Request.application
    def app(request: Request) -> Response:
        adapter = url_map.bind_to_environ(request.environ)
        endpoint, values = adapter.match()

        if endpoint == "dashboard":
            return render_dashboard(
                error=request.args.get("error", "").strip(),
                info=request.args.get("info", "").strip(),
                page_view=request.args.get("view", "").strip(),
            )

        if endpoint == "favicon":
            favicon_path = static_root / "favicon.ico"
            if not favicon_path.exists():
                raise NotFound()
            return Response(favicon_path.read_bytes(), mimetype="image/x-icon")

        if endpoint == "create_job":
            upload_files = [item for item in request.files.getlist("files") if item and item.filename]
            output_format = request.form.get("output_format", "").strip().lower()
            if not upload_files or not output_format:
                query = urlencode({"error": "pick at least one file and an output format"})
                return redirect(f"/?{query}")
            source_names = [item.filename for item in upload_files]
            shared_outputs = registry.shared_outputs(source_names)
            if output_format not in shared_outputs:
                return render_dashboard(
                    error="that output format is not available for the selected files",
                    status=400,
                )
            option_schema = schema_for_selection(registry, source_names, output_format)
            conversion_options, option_errors = normalize_submitted_options(request.form, option_schema)
            if option_errors:
                return render_dashboard(error="; ".join(option_errors), status=400)
            job = jobs.create_job(source_names, output_format, conversion_options=conversion_options)
            for item, task in zip(upload_files, job.tasks, strict=False):
                source_path = storage.save_upload(job.job_id, task.task_id, item.filename, item.stream.read())
                if queue is not None:
                    queue.enqueue(
                        QueueItem(
                            job_id=job.job_id,
                            task_id=task.task_id,
                            source_path=source_path,
                            source_name=item.filename,
                            output_format=job.output_format,
                            conversion_options=job.conversion_options,
                        )
                    )
            return redirect(f"/jobs/{job.job_id}")

        if endpoint == "job":
            job = jobs.jobs.get(values["job_id"])
            if job is None:
                raise NotFound()
            template = env.get_template("job.html")
            return Response(
                template.render(
                    job=job,
                    payload=_job_payload(storage, job),
                    page_view=_job_view(request.args.get("view", "").strip()),
                    srv_info=_disk_banner(storage.root),
                    asset_version=asset_version,
                ),
                mimetype="text/html",
            )

        if endpoint == "job_status":
            job = jobs.jobs.get(values["job_id"])
            if job is None:
                raise NotFound()
            return Response(json.dumps(_job_payload(storage, job)), mimetype="application/json")

        if endpoint == "job_bundle":
            job = jobs.jobs.get(values["job_id"])
            if job is None:
                raise NotFound()
            payload = BytesIO()
            with ZipFile(payload, "w") as archive:
                for task in job.completed_results:
                    record = storage.results.get(task.result_id)
                    if not record:
                        continue
                    result_path = Path(record.stored_path)
                    if result_path.exists():
                        archive.write(result_path, arcname=record.filename)
            return Response(
                payload.getvalue(),
                mimetype="application/zip",
                headers={"Content-Disposition": f'attachment; filename="{job.job_id}.zip"'},
            )

        if endpoint == "result_download":
            record = storage.results.get(values["result_id"])
            if record is None:
                raise NotFound()
            output_path = Path(record.stored_path)
            if not output_path.exists():
                raise NotFound()
            payload = output_path.read_bytes()
            storage.mark_downloaded(record.result_id, output_path)
            return Response(
                payload,
                mimetype="application/octet-stream",
                headers={"Content-Disposition": f'attachment; filename="{record.filename}"'},
            )

        if endpoint == "server_log":
            message = request.form.get("message", "").strip()
            if not message:
                return Response(
                    json.dumps({"ok": False, "error": "message required"}),
                    mimetype="application/json",
                    status=400,
                )
            remote_addr = request.remote_addr or "-"
            print(f"server-log [{remote_addr}] {message}", file=sys.stdout, flush=True)
            return Response(
                json.dumps({"ok": True, "message": message}),
                mimetype="application/json",
            )

        if endpoint == "result_delete":
            if request.method not in {"POST", "DELETE"}:
                raise NotFound()
            if not storage.delete_result(values["result_id"]):
                raise NotFound()
            if request.accept_mimetypes.best == "application/json":
                return Response(
                    json.dumps({"ok": True, "result_id": values["result_id"]}),
                    mimetype="application/json",
                )
            query = urlencode({"info": "ready output removed"})
            return redirect(f"/?{query}")

        raise NotFound()

    wrapped = SharedDataMiddleware(app, {"/static": str(static_root)})
    wrapped.storage = storage
    wrapped.jobs = jobs
    wrapped.converter = converter
    wrapped.queue = queue
    return wrapped
