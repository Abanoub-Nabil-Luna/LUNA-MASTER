from __future__ import annotations

import csv
import json

import pytest

from luna_data_analysis import DataAnalysisError, LunaDataAnalyzer


def test_csv_profile_returns_aggregates_missing_values_and_duplicate_rows(tmp_path):
    source = tmp_path / "sales.csv"
    source.write_text(
        "amount,region,orders\n"
        "10,North,1\n"
        "20,South,2\n"
        "20,South,2\n"
        ",North,4\n",
        encoding="utf-8",
    )
    analyzer = LunaDataAnalyzer(tmp_path)
    result = analyzer.analyze_csv(source)

    assert result["rows_analyzed"] == 4
    assert result["columns"] == 3
    assert result["duplicate_rows"] == 1
    assert result["truncated"] is False
    amount = next(row for row in result["columns_profile"] if row["name"] == "amount")
    assert amount["kind"] == "numeric"
    assert amount["missing"] == 1
    assert amount["statistics"] == {
        "min": 10.0,
        "max": 20.0,
        "mean": 16.666667,
        "median": 20.0,
    }
    region = next(row for row in result["columns_profile"] if row["name"] == "region")
    assert region["kind"] == "categorical"
    assert region["distinct"] == 2
    serialized = json.dumps(result, ensure_ascii=False)
    assert "North" not in serialized
    assert "South" not in serialized
    assert "10,North" not in serialized


def test_csv_profile_supports_arabic_digits_and_semicolon_delimiter(tmp_path):
    source = tmp_path / "arabic.csv"
    source.write_text(
        "القيمة;الوصف\n١٢٫٥;أول\n٢٥٫٥;ثاني\n",
        encoding="utf-8-sig",
    )
    result = LunaDataAnalyzer(tmp_path).analyze_csv(source)
    numeric = next(row for row in result["columns_profile"] if row["name"] == "القيمة")
    assert numeric["kind"] == "numeric"
    assert numeric["statistics"]["mean"] == 19.0


def test_csv_profile_respects_row_limit_and_marks_truncation(tmp_path):
    source = tmp_path / "rows.csv"
    source.write_text("value\n1\n2\n3\n", encoding="utf-8")
    result = LunaDataAnalyzer(tmp_path).analyze_csv(source, max_rows=2)
    assert result["rows_analyzed"] == 2
    assert result["truncated"] is True


def test_csv_profile_restricts_files_to_explicit_allowed_user_roots(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    external = tmp_path / "private.csv"
    external.write_text("value\n123\n", encoding="utf-8")

    with pytest.raises(DataAnalysisError, match="لخصوصية البيانات"):
        LunaDataAnalyzer(project, home=tmp_path / "empty-home").analyze_csv(external)


def test_csv_profile_rejects_symlinked_and_non_csv_files(tmp_path):
    source = tmp_path / "normal.csv"
    source.write_text("value\n1\n", encoding="utf-8")
    linked = tmp_path / "linked.csv"
    try:
        linked.symlink_to(source)
    except (OSError, NotImplementedError):
        pytest.skip("File symlinks are not available in this environment.")
    analyzer = LunaDataAnalyzer(tmp_path)

    with pytest.raises(DataAnalysisError, match="روابط"):
        analyzer.analyze_csv(linked)

    non_csv = tmp_path / "normal.txt"
    non_csv.write_text("not a csv", encoding="utf-8")
    with pytest.raises(DataAnalysisError, match="CSV فقط"):
        analyzer.analyze_csv(non_csv)


def test_csv_profile_rejects_duplicate_headers_and_oversized_file(tmp_path):
    duplicate = tmp_path / "duplicate.csv"
    duplicate.write_text("value,VALUE\n1,2\n", encoding="utf-8")
    analyzer = LunaDataAnalyzer(tmp_path)
    with pytest.raises(DataAnalysisError, match="عناوين الأعمدة المكررة"):
        analyzer.analyze_csv(duplicate)

    large = tmp_path / "large.csv"
    large.write_bytes(b"value\n" + b"x" * (analyzer.MAX_FILE_BYTES + 1))
    with pytest.raises(DataAnalysisError, match="8 ميجابايت"):
        analyzer.analyze_csv(large)


def test_csv_profile_handles_invalid_encodings_without_leaking_file_contents(tmp_path):
    source = tmp_path / "bad.csv"
    source.write_bytes(b"value\n\xff\xfe")
    analyzer = LunaDataAnalyzer(tmp_path)
    with pytest.raises(DataAnalysisError, match="UTF-8"):
        analyzer.analyze_csv(source)


def test_allowed_root_files_work_outside_the_project(tmp_path):
    home = tmp_path / "home"
    documents = home / "Documents"
    documents.mkdir(parents=True)
    source = documents / "budget.csv"
    with source.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["amount"])
        writer.writerow(["5"])
        writer.writerow(["15"])
    result = LunaDataAnalyzer(tmp_path / "project", home=home).analyze_csv(source)
    assert result["rows_analyzed"] == 2
    assert result["columns_profile"][0]["statistics"]["mean"] == 10.0


def _write_csv(tmp_path, content, name="data.csv"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_correlations_compute_pearson_and_flag_strength(tmp_path):
    from modules.core.integrations.luna_data_analysis import LunaDataAnalyzer
    path = _write_csv(tmp_path, "x,y,z\n1,2,a\n2,4,b\n3,6,c\n4,8,d\n5,10,e\n")
    out = LunaDataAnalyzer(tmp_path).correlations(path)
    pair_xy = next(p for p in out["pairs"] if {p["a"], p["b"]} == {"x", "y"})
    assert pair_xy["pearson_r"] == 1.0 and pair_xy["strength"] == "strong"
    assert pair_xy["n"] == 5
    assert "السببية" in out["note"]


def test_distribution_bins_and_quantiles(tmp_path):
    from modules.core.integrations.luna_data_analysis import LunaDataAnalyzer
    rows = "\n".join(f"v\n{i}" for i in range(1, 21))
    path = _write_csv(tmp_path, rows + "\n")
    out = LunaDataAnalyzer(tmp_path).distribution(path, "v", bins=4)
    assert out["n"] == 20 and out["min"] == 1 and out["max"] == 20
    assert len(out["histogram"]) == 4
    assert sum(bin_["count"] for bin_ in out["histogram"]) == 20
    assert set(out["quantiles"]) == {"q1", "q2", "q3"}
    try:
        LunaDataAnalyzer(tmp_path).distribution(path, "غير موجود")
    except Exception as exc:
        assert "غير موجود" in str(exc)
    else:
        raise AssertionError("unknown column must be rejected")


def test_group_compare_means_and_counts(tmp_path):
    from modules.core.integrations.luna_data_analysis import LunaDataAnalyzer
    path = _write_csv(tmp_path, "group,value\nأ,10\nأ,20\nب,5\nب,15\nب,25\n,99\n")
    out = LunaDataAnalyzer(tmp_path).group_compare(path, "group", "value")
    groups = {g["group"]: g for g in out["groups"]}
    assert groups["أ"]["count"] == 2 and groups["أ"]["mean"] == 15
    assert groups["ب"]["count"] == 3 and groups["ب"]["median"] == 15
    assert all("" != g["group"] for g in out["groups"])  # المجموعات الفارغة مستبعدة
    try:
        LunaDataAnalyzer(tmp_path).group_compare(path, "value", "group")
    except Exception as exc:
        assert "لا توجد قيم رقمية" in str(exc) or "يتجاوز الحد" in str(exc)
    else:
        raise AssertionError("non-numeric grouping must be rejected")
