# -*- coding: utf-8 -*-
"""اختبارات ربط استيراد ملفات المستخدم (CSV/JSON/Excel) بالواجهة — نظام #16.

بناء الواجهة offscreen بلا مكتبات ثقيلة، وملفات مؤقتة عبر tmp_path؛
ملف Excel اختباري يُبنى بـzipfile بلا openpyxl. بلا شبكة وبلا رفع بيانات،
والقيم في الملفات المؤقتة أرقام وأسماء أعمدة فقط.
"""
from __future__ import annotations

import json
import os
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "modules" / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from modules.core.integrations.luna_data_analysis import (  # noqa: E402
    DataAnalysisError,
    LunaDataAnalyzer,
)
from modules.ui.local_data_analysis_ui import build_local_data_analysis_section  # noqa: E402


@pytest.fixture()
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _write_json(path: Path, payload) -> Path:
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def _col_letter(index: int) -> str:
    """حرف عمود Excel (1-based): A، B، …، AA، …"""
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters


def _write_xlsx(path: Path, header, rows) -> Path:
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    parts = []
    for r_index, row in enumerate([header] + list(rows), start=1):
        cells = []
        for c_index, value in enumerate(row, start=1):
            cells.append(
                f'<c r="{_col_letter(c_index)}{r_index}" t="inlineStr">'
                f"<is><t>{escape(str(value))}</t></is></c>"
            )
        parts.append(f'<row r="{r_index}">' + "".join(cells) + "</row>")
    sheet = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        f'<worksheet xmlns="{ns}"><sheetData>' + ''.join(parts) + '</sheetData></worksheet>'
    )
    content_types = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">"
        "<Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>"
        "<Default Extension=\"xml\" ContentType=\"application/xml\"/>"
        "<Override PartName=\"/xl/worksheets/sheet1.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml\"/>"
        "</Types>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    return path


# ---------- المحرك: JSON ----------

def test_json_records_support_full_pipeline(tmp_path):
    path = _write_json(tmp_path / "sales.json", [
        {"x": "1", "y": "2"},
        {"x": "2", "y": "4"},
        {"x": "3", "y": "6"},
    ])
    analyzer = LunaDataAnalyzer(tmp_path)
    out = analyzer.correlations(path)
    pair = next(p for p in out["pairs"] if {p["a"], p["b"]} == {"x", "y"})
    assert pair["pearson_r"] == 1.0 and pair["strength"] == "strong"
    summary = analyzer.read_user_table(path)
    assert summary["format"] == "json"
    assert summary["columns"] == ["x", "y"]
    assert summary["row_count"] == 3
    assert summary["duplicate_rows"] == 0
    serialized = json.dumps(summary, ensure_ascii=False)
    assert '"1"' not in serialized and '"2"' not in serialized  # لا قيم صفوف


def test_json_columns_format_and_duplicates(tmp_path):
    path = _write_json(tmp_path / "cols.json", {"a": ["1", "2", "2"], "b": ["3", "4", "4"]})
    summary = LunaDataAnalyzer(tmp_path).read_user_table(path)
    assert summary["columns"] == ["a", "b"]
    assert summary["row_count"] == 3
    assert summary["duplicate_rows"] == 1


def test_json_rejects_bad_shapes_and_broken_bytes(tmp_path):
    analyzer = LunaDataAnalyzer(tmp_path)
    bad_shape = _write_json(tmp_path / "bad.json", [1, 2, 3])
    with pytest.raises(DataAnalysisError, match="بنية JSON غير مدعومة"):
        analyzer.read_user_table(bad_shape)
    broken = tmp_path / "broken.json"
    broken.write_text("{oops", encoding="utf-8")
    with pytest.raises(DataAnalysisError, match="تعذر تحليل JSON"):
        analyzer.read_user_table(broken)


def test_json_row_limit_marks_truncation(tmp_path):
    path = _write_json(tmp_path / "rows.json", [{"v": str(i)} for i in range(1, 6)])
    summary = LunaDataAnalyzer(tmp_path).read_user_table(path, max_rows=2)
    assert summary["row_count"] == 2 and summary["truncated"] is True


# ---------- المحرك: Excel ----------

def test_xlsx_supports_full_pipeline(tmp_path):
    path = _write_xlsx(tmp_path / "table.xlsx", ["x", "y"], [["1", "2"], ["2", "4"], ["3", "6"]])
    analyzer = LunaDataAnalyzer(tmp_path)
    out = analyzer.correlations(path)
    pair = next(p for p in out["pairs"] if {p["a"], p["b"]} == {"x", "y"})
    assert pair["pearson_r"] == 1.0
    summary = analyzer.read_user_table(path)
    assert summary["format"] == "xlsx"
    assert summary["columns"] == ["x", "y"] and summary["row_count"] == 3


def test_xlsx_column_limit_and_long_headers(tmp_path):
    path = _write_xlsx(tmp_path / "wide.xlsx", [f"c{i}" for i in range(101)], [["1"] * 101])
    analyzer = LunaDataAnalyzer(tmp_path)
    with pytest.raises(DataAnalysisError, match="عدد الأعمدة يتجاوز الحد"):
        analyzer.read_user_table(path)
    long_name = "ن" * 200
    short = _write_xlsx(tmp_path / "long.xlsx", [long_name], [["1"]])
    summary = analyzer.read_user_table(short)
    assert len(summary["columns"][0]) == 120


# ---------- عقود التوافق ----------

def test_unsupported_suffix_keeps_pinned_csv_message(tmp_path):
    stray = tmp_path / "normal.txt"
    stray.write_text("not a table", encoding="utf-8")
    with pytest.raises(DataAnalysisError, match="CSV فقط"):
        LunaDataAnalyzer(tmp_path).read_user_table(stray)


def test_json_oversize_uses_generic_size_message(tmp_path, monkeypatch):
    monkeypatch.setattr(LunaDataAnalyzer, "MAX_FILE_BYTES", 8)
    path = _write_json(tmp_path / "big.json", [{"v": "x" * 64}])
    with pytest.raises(DataAnalysisError, match="حجم الملف أكبر من 8 ميجابايت"):
        LunaDataAnalyzer(tmp_path).read_user_table(path)


# ---------- الواجهة ----------

def test_section_placeholder_and_message_support_new_formats(qapp):
    from PySide6.QtWidgets import QPlainTextEdit, QLineEdit

    section = build_local_data_analysis_section()
    path_input = section.findChild(QLineEdit, "dataAnalysisPathInput")
    assert path_input is not None
    assert "CSV أو JSON أو Excel" in path_input.placeholderText()
    section._run_analysis("correlations")  # noqa: SLF001 — نقطة الاختبار المعمولة
    output = section.findChild(QPlainTextEdit, "dataAnalysisOutput")
    assert "اختر ملف بيانات أولًا." in output.toPlainText()


def test_ui_runs_correlations_on_json(qapp, tmp_path):
    from PySide6.QtWidgets import QLineEdit, QPlainTextEdit

    path = _write_json(tmp_path / "ui.json", [
        {"x": "1", "y": "2"},
        {"x": "2", "y": "4"},
    ])
    section = build_local_data_analysis_section(analyzer=LunaDataAnalyzer(tmp_path))
    section.findChild(QLineEdit, "dataAnalysisPathInput").setText(str(path))
    section._run_analysis("correlations")  # noqa: SLF001
    text = section.findChild(QPlainTextEdit, "dataAnalysisOutput").toPlainText()
    assert "⚠️" not in text
    assert "صفوف محللة" in text


def test_ui_runs_distribution_on_json_numeric_column(qapp, tmp_path):
    from PySide6.QtWidgets import QLineEdit, QPlainTextEdit

    path = _write_json(tmp_path / "dist.json", {"v": ["1", "2", "3", "4"]})
    section = build_local_data_analysis_section(analyzer=LunaDataAnalyzer(tmp_path))
    section.findChild(QLineEdit, "dataAnalysisPathInput").setText(str(path))
    section.findChild(QLineEdit, "dataAnalysisValueColumn").setText("v")
    section._run_analysis("distribution")  # noqa: SLF001
    text = section.findChild(QPlainTextEdit, "dataAnalysisOutput").toPlainText()
    assert text.strip() and "⚠️" not in text