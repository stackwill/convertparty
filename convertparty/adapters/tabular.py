from __future__ import annotations

from pathlib import Path

from convertparty.adapters.common import AdapterError, run_subprocess


def convert_tabular(source: Path, dest: Path, *, env: dict[str, str] | None = None) -> None:
    source_ext = _normalize_tabular_ext(source.suffix)
    dest_ext = _normalize_tabular_ext(dest.suffix)
    relation = _read_relation(source, source_ext)
    if dest_ext == "json":
        result = run_subprocess(
            ["duckdb", "-json", "-no-stdin", "-c", f"SELECT * FROM {relation};"],
            env=env,
            timeout=1800,
        )
        dest.write_text(result.stdout, encoding="utf-8")
        return

    destination_sql = _write_target(dest, dest_ext)
    sql = f"COPY (SELECT * FROM {relation}) TO {destination_sql};"
    run_subprocess(["duckdb", "-no-stdin", "-c", sql], env=env, timeout=1800)


def _read_relation(source: Path, source_ext: str) -> str:
    quoted = _sql_string(source)
    if source_ext == "csv":
        return f"read_csv_auto({quoted}, HEADER=true)"
    if source_ext == "tsv":
        return f"read_csv_auto({quoted}, HEADER=true, DELIM='\\t')"
    if source_ext in {"json", "jsonl"}:
        return f"read_json_auto({quoted})"
    if source_ext == "parquet":
        return f"read_parquet({quoted})"
    raise AdapterError(f"unsupported tabular input: {source_ext}")


def _write_target(dest: Path, dest_ext: str) -> str:
    quoted = _sql_string(dest)
    if dest_ext == "csv":
        return f"{quoted} (FORMAT CSV, HEADER true)"
    if dest_ext == "tsv":
        return f"{quoted} (FORMAT CSV, DELIMITER '\\t', HEADER true)"
    if dest_ext == "jsonl":
        return f"{quoted} (FORMAT JSON)"
    if dest_ext == "parquet":
        return f"{quoted} (FORMAT PARQUET)"
    raise AdapterError(f"unsupported tabular output: {dest_ext}")


def _normalize_tabular_ext(ext: str) -> str:
    return ext.lower().lstrip(".")


def _sql_string(path: Path) -> str:
    return "'" + str(path).replace("'", "''") + "'"
