# -*- coding: utf-8 -*-
"""اختبارات واجهة تحليل البيانات المحلية — نظام #16."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / "modules" / "core"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from luna_data_analysis import LunaDataAnalyzer  # noqa: E402
from modules.ui.local_data_analysis_ui import (  # noqa: E402
    build_local_data_analysis_section,
    format_correlations,
    format_distribution,
    format_group_compare,
)

pytest.importorskip("PySide6.QtWidgets")


def _write_csv(tmp_path: Path) -> Path:
    csv_path = tmp_path / "data.csv"
    csv_path.write_text(
        "group,value,other\n" + "".join(
            f"a,{10 + (i % 5)},x\nb,{20 + (i % 7)},y\n" for i in range(40)
        ),
        encoding="utf-8",
    )
    return csv_path


def test_format_distribution_renders_bars_and_privacy_note():
    result = {
        "file": "data.csv", "column": "value", "n": 40, "min": 10, "max": 26,
        "mean": 17.5, "median": 17.0, "quantiles": {"q1": 13.0, "q2": 17.0, "q3": 21.0},
        "histogram": [{"bin": "[10، 13)", "count": 8}, {"bin": "[13، 16)", "count": 16},
                      {"bin": "[16، 19)", "count": 0}],
        "truncated": False, "privacy": "تجميعات فقط؛ لا صفوف مصدر تُرجَع.",
    }
    text = format_distribution(result)
    assert "المدرج" not in text and "value" in text and "الوسيط: 17.0" in text
    bar_full = "█" * 24
    assert bar_full in text, "أعلى سلة تمتلئ بالعرض الكامل"
    assert "[16، 19) — 0 \n" in text or "[16، 19) — 0" in text, "سلة صفرية بلا شريط"
    assert "لا صفوف مصدر تُرجَع" in text
    assert "5000 صف" not in text, "بلا اقتطاع لا يظهر تنبيه الاقتطاع"
    assert format_distribution({"n": 1}) == "نتيجة توزيع غير صالحة."


def test_format_correlations_sorts_by_strength_and_denies_causation():
    result = {
        "file": "data.csv", "rows_analyzed": 40,
        "pairs": [
            {"a": "b", "b": "other", "n": 40, "pearson_r": 0.2, "strength": "weak"},
            {"a": "value", "b": "other", "n": 40, "pearson_r": 0.9, "strength": "strong"},
        ],
        "note": "الارتباط لا يعني السببية؛ القيم الحقيقية فقط دخلت الحساب.", "truncated": False,
    }
    text = format_correlations(result)
    lines = [line for line in text.splitlines() if "↔" in line]
    assert lines[0].startswith("value"), "الأقوى أولًا حسب |r|"
    assert "(قوية)" in text and "(ضعيفة)" in text
    assert "لا يعني السببية" in text
    assert format_correlations({"rows": 1}) == "نتيجة ارتباطات غير صالحة."


def test_format_group_compare_lists_groups_without_rows():
    result = {
        "file": "data.csv", "group_column": "group", "value_column": "value",
        "rows_analyzed": 40,
        "groups": [{"group": "a", "count": 20, "mean": 12.0, "median": 12.0, "min": 10, "max": 14},
                   {"group": "b", "count": 20, "mean": 23.0, "median": 23.0, "min": 20, "max": 26}],
        "truncated": False, "privacy": "إحصاءات المجموعات فقط؛ لا قيم صفوف فردية تُرجَع.",
    }
    text = format_group_compare(result)
    assert "a: عدد=20 · متوسط=12.0" in text
    assert "b: عدد=20 · متوسط=23.0" in text
    assert "لا قيم صفوف فردية" in text
    assert format_group_compare({}) == "نتيجة مقارنة غير صالحة."


def test_widget_runs_real_local_analysis_end_to_end(tmp_path):
    from PySide6.QtWidgets import QApplication
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    csv_path = _write_csv(tmp_path)
    analyzer = LunaDataAnalyzer(project_root=tmp_path)
    section = build_local_data_analysis_section(analyzer=analyzer)
    from PySide6.QtWidgets import QLineEdit
    path_input = section.findChild(QLineEdit, "dataAnalysisPathInput")
    path_input.setText(str(csv_path))
    result_text = section._run_analysis("correlations")
    assert "↔" in result_text and "لا يعني السببية" in result_text

    value_col = section.findChild(QLineEdit, "dataAnalysisValueColumn")
    value_col.setText("value")
    result_text = section._run_analysis("distribution")
    assert "█" in result_text and "المتوسط" in result_text

    group_col = section.findChild(QLineEdit, "dataAnalysisGroupColumn")
    group_col.setText("group")
    result_text = section._run_analysis("group_compare")
    assert "a: عدد=" in result_text and "b: عدد=" in result_text
    app.processEvents()


def test_widget_privacy_gate_blocks_analysis_with_explicit_message(tmp_path):
    from PySide6.QtWidgets import QApplication, QLineEdit
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    csv_path = _write_csv(tmp_path)

    def gate():
        raise RuntimeError("وضع الخصوصية الخاص مفعّل على الكمبيوتر — تحليل ملفات البيانات متوقف.")

    section = build_local_data_analysis_section(analyzer=LunaDataAnalyzer(project_root=tmp_path), authorize=gate)
    path_input = section.findChild(QLineEdit, "dataAnalysisPathInput")
    path_input.setText(str(csv_path))
    text = section._run_analysis("correlations")
    assert "وضع الخصوصية الخاص" in text and "RuntimeError" in text
    app.processEvents()
