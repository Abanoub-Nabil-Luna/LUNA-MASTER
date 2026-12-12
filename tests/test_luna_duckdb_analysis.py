from __future__ import annotations

import json
from pathlib import Path

import pytest

from luna_data_analysis import DataAnalysisError, LunaDataAnalyzer
from luna_duckdb_analysis import LunaDuckDBAnalyzer

duckdb = pytest.importorskip("duckdb")


def _profile(tmp_path: Path, source: Path):
    guard = LunaDataAnalyzer(tmp_path, home=tmp_path / "empty-home")
    return LunaDuckDBAnalyzer(guard).profile_dataset(source)


@pytest.mark.parametrize(
    ("suffix", "contents", "expected_rows"),
    [
        (".csv", "region,amount\nNorth,10\nSouth,20\n", 2),
        (".json", '[{"region":"North","amount":10},{"region":"South","amount":20}]', 2),
        (".jsonl", '{"region":"North","amount":10}\n{"region":"South","amount":20}\n', 2),
        (".ndjson", '{"region":"North","amount":10}\n{"region":"South","amount":20}\n', 2),
    ],
)
def test_duckdb_profiles_supported_formats_without_returning_rows_or_categories(
    tmp_path, suffix, contents, expected_rows
):
    source = tmp_path / ("dataset" + suffix)
    source.write_text(contents, encoding="utf-8")

    result = _profile(tmp_path, source)

    assert result["engine"].startswith("DuckDB ")
    assert result["format"] == suffix.lstrip(".")
    assert result["rows_analyzed"] == expected_rows
    assert result["columns"] == 2
    serialized = json.dumps(result, ensure_ascii=False)
    assert "North" not in serialized
    assert "South" not in serialized
    assert '"amount"' in serialized
    amount = next(item for item in result["columns_profile"] if item["name"] == "amount")
    assert amount["statistics"]["min"] == 10
    assert amount["statistics"]["max"] == 20
    assert amount["statistics"]["mean"] == 15.0


def test_duckdb_reads_parquet_and_returns_aggregates_only(tmp_path):
    source = tmp_path / "dataset.parquet"
    connection = duckdb.connect()
    try:
        connection.execute("CREATE TABLE sample (category VARCHAR, amount INTEGER)")
        connection.execute("INSERT INTO sample VALUES ('North', 10), ('South', 20)")
        connection.table("sample").write_parquet(str(source))
    finally:
        connection.close()

    result = _profile(tmp_path, source)

    assert result["format"] == "parquet"
    assert result["rows_analyzed"] == 2
    assert "North" not in json.dumps(result)
    amount = next(item for item in result["columns_profile"] if item["name"] == "amount")
    assert amount["statistics"] == {"min": 10, "max": 20, "mean": 15.0}


def test_duckdb_uses_the_existing_local_path_guard(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    outside = tmp_path / "outside.parquet"
    outside.write_bytes(b"not a parquet file")
    guard = LunaDataAnalyzer(project, home=tmp_path / "empty-home")
    analyzer = LunaDuckDBAnalyzer(guard)

    with pytest.raises(DataAnalysisError, match="لخصوصية البيانات"):
        analyzer.profile_dataset(outside)


def test_duckdb_rejects_unsupported_suffix_before_engine_read(tmp_path):
    source = tmp_path / "dataset.xlsx"
    source.write_bytes(b"not an xlsx")
    analyzer = LunaDuckDBAnalyzer(
        LunaDataAnalyzer(tmp_path, home=tmp_path / "empty-home")
    )

    with pytest.raises(DataAnalysisError, match="CSV أو Parquet أو JSON"):
        analyzer.profile_dataset(source)


def test_duckdb_rejects_oversized_files_before_engine_creation(tmp_path, monkeypatch):
    monkeypatch.setattr(LunaDuckDBAnalyzer, "MAX_FILE_BYTES", 4)
    source = tmp_path / "large.csv"
    source.write_bytes(b"12345")
    analyzer = LunaDuckDBAnalyzer(
        LunaDataAnalyzer(tmp_path, home=tmp_path / "empty-home")
    )

    with pytest.raises(DataAnalysisError, match="حجم الملف"):
        analyzer.profile_dataset(source)


def test_duckdb_rejects_glob_metacharacters(tmp_path):
    source = tmp_path / "dataset[1].csv"
    source.write_text("value\n1\n", encoding="utf-8")
    analyzer = LunaDuckDBAnalyzer(
        LunaDataAnalyzer(tmp_path, home=tmp_path / "empty-home")
    )

    with pytest.raises(DataAnalysisError, match="wildcard"):
        analyzer.profile_dataset(source)


def test_duckdb_accepts_local_paths_with_quotes_safely(tmp_path):
    source = tmp_path / "owner's dataset.csv"
    source.write_text("amount\n10\n20\n", encoding="utf-8")

    result = _profile(tmp_path, source)

    assert result["rows_analyzed"] == 2
    assert result["file"] == source.name


def test_duckdb_rejects_long_column_names(tmp_path):
    source = tmp_path / "long.csv"
    source.write_text(("x" * 121) + "\n1\n", encoding="utf-8")
    analyzer = LunaDuckDBAnalyzer(
        LunaDataAnalyzer(tmp_path, home=tmp_path / "empty-home")
    )

    with pytest.raises(DataAnalysisError, match="عناوين الأعمدة"):
        analyzer.profile_dataset(source)
