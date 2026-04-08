from __future__ import annotations

from pathlib import Path
import shutil

import pytest

from convertparty.convert import Converter
from convertparty.registry import RouteRegistry


pytestmark = pytest.mark.skipif(
    not all(shutil.which(name) for name in ("duckdb", "yq", "xq", "tomlq")),
    reason="duckdb and structured-data tools are required",
)


def test_converter_handles_structured_data_routes(tmp_path: Path):
    registry = RouteRegistry.default(available_tools={"structured"})
    converter = Converter(registry)

    xml_source = tmp_path / "config.xml"
    xml_source.write_text("<root><answer>42</answer></root>\n", encoding="utf-8")
    yaml_dest = tmp_path / "config.yaml"
    converter.convert(xml_source.name, xml_source, "yaml", yaml_dest)
    assert "answer: '42'" in yaml_dest.read_text(encoding="utf-8")

    json_source = tmp_path / "settings.json"
    json_source.write_text('{"name":"convertparty","items":[1,2]}\n', encoding="utf-8")
    toml_dest = tmp_path / "settings.toml"
    converter.convert(json_source.name, json_source, "toml", toml_dest)
    toml_text = toml_dest.read_text(encoding="utf-8")
    assert 'name = "convertparty"' in toml_text
    assert "items = [1, 2]" in toml_text


def test_converter_handles_tabular_routes(tmp_path: Path):
    registry = RouteRegistry.default(available_tools={"duckdb"})
    converter = Converter(registry)

    csv_source = tmp_path / "rows.csv"
    csv_source.write_text("name,count\nalpha,1\nbeta,2\n", encoding="utf-8")

    json_dest = tmp_path / "rows.json"
    converter.convert(csv_source.name, csv_source, "json", json_dest)
    json_text = json_dest.read_text(encoding="utf-8")
    assert '"name":"alpha"' in json_text
    assert '"count":1' in json_text

    parquet_dest = tmp_path / "rows.parquet"
    converter.convert(csv_source.name, csv_source, "parquet", parquet_dest)
    assert parquet_dest.exists()
    assert parquet_dest.stat().st_size > 0

    jsonl_source = tmp_path / "rows.jsonl"
    jsonl_source.write_text('{"name":"alpha","count":1}\n{"name":"beta","count":2}\n', encoding="utf-8")
    tsv_dest = tmp_path / "rows.tsv"
    converter.convert(jsonl_source.name, jsonl_source, "tsv", tsv_dest)
    tsv_text = tsv_dest.read_text(encoding="utf-8")
    assert tsv_text.splitlines()[0] == "name\tcount"
    assert "alpha\t1" in tsv_text
