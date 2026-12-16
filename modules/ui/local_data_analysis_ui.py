# -*- coding: utf-8 -*-
"""واجهة تحليل البيانات المحلية — نظام #16 (data_science).

قسم داخل صفحة الملفات: المستخدم يستورد CSV من جهازه، والتحليل يتم عبر
LunaDataAnalyzer الحالي (إحصاء صافٍ بلا numpy وبلا شبكة وبلا رفع صفوف)،
ويُعرض كنص عربي مع مدرج تكراري بمحارف █. بلا matplotlib ولا تبعيات جديدة.
بوابة authorize اختيارية تمرر من main لتعطيل التحليل في وضع الخصوصية الخاص.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QPushButton, QVBoxLayout,
                               QWidget)

_BAR_WIDTH = 24


def _bar(count: int, max_count: int) -> str:
    """شريط █ متناسب — بلا ادعاء دقة أكبر من العدد المكتوب بجانبه."""
    if max_count <= 0 or count <= 0:
        return ""
    return "█" * max(1, round(count / max_count * _BAR_WIDTH))


def format_distribution(result: dict[str, Any]) -> str:
    """توزيع عمود: ملخص + مدرج تكراري نصي من histogram الحقيقي."""
    if not isinstance(result, dict) or "histogram" not in result:
        return "نتيجة توزيع غير صالحة."
    lines = [
        f"العمود: {result.get('column', '')} — عدد القيم الرقمية: {result.get('n', 0)}",
        f"أدنى: {result.get('min')} · أعلى: {result.get('max')} · المتوسط: {result.get('mean')} · الوسيط: {result.get('median')}",
        "الأرباع: " + " · ".join(f"{k}={v}" for k, v in (result.get("quantiles") or {}).items()),
        "",
    ]
    histogram = result.get("histogram") or []
    max_count = max((int(row.get("count", 0)) for row in histogram), default=0)
    for row in histogram:
        count = int(row.get("count", 0))
        lines.append(f"{row.get('bin', '')} — {count} {'| ' + _bar(count, max_count) if count else ''}")
    if result.get("truncated"):
        lines.append("تنبيه: العينة اقتُطعت عند السقف الآمن (5000 صف).")
    lines.append(str(result.get("privacy", "")))
    return "\n".join(lines)


def format_correlations(result: dict[str, Any]) -> str:
    """ارتباطات بيرسون: أقوى الاقترانات أولًا — مع رفض صريح للسببية."""
    if not isinstance(result, dict) or "pairs" not in result:
        return "نتيجة ارتباطات غير صالحة."
    strength_ar = {"strong": "قوية", "moderate": "متوسطة", "weak": "ضعيفة"}
    lines = [f"الملف: {result.get('file', '')} — صفوف محللة: {result.get('rows_analyzed', 0)}", ""]
    pairs = sorted(result.get("pairs") or [], key=lambda p: -abs(float(p.get("pearson_r", 0))))
    for pair in pairs[:20]:
        lines.append(
            f"{pair.get('a')} ↔ {pair.get('b')} — r={pair.get('pearson_r')} "
            f"({strength_ar.get(pair.get('strength'), pair.get('strength'))}) · n={pair.get('n')}"
        )
    if not pairs:
        lines.append("لا توجد أعمدة رقمية كافية (يلزم 3 قيم على الأقل لكل عمود).")
    lines.append("")
    lines.append(str(result.get("note", "")))
    if result.get("truncated"):
        lines.append("تنبيه: العينة اقتُطعت عند السقف الآمن (5000 صف).")
    return "\n".join(lines)


def format_group_compare(result: dict[str, Any]) -> str:
    """مقارنة مجموعات: عدد/متوسط/وسيط/مدى لكل مجموعة — بلا صفوف فردية."""
    if not isinstance(result, dict) or "groups" not in result:
        return "نتيجة مقارنة غير صالحة."
    lines = [
        f"المجموعات حسب «{result.get('group_column', '')}» على «{result.get('value_column', '')}» "
        f"— صفوف: {result.get('rows_analyzed', 0)}", "",
    ]
    for group in result.get("groups") or []:
        lines.append(
            f"{group.get('group')}: عدد={group.get('count')} · متوسط={group.get('mean')} "
            f"· وسيط={group.get('median')} · مدى=[{group.get('min')}، {group.get('max')}]"
        )
    if result.get("truncated"):
        lines.append("تنبيه: العينة اقتُطعت عند السقف الآمن (5000 صف).")
    lines.append(str(result.get("privacy", "")))
    return "\n".join(lines)


def _default_analyzer() -> Any:
    from luna_data_analysis import LunaDataAnalyzer  # sys.path يتضمن modules/core في main
    return LunaDataAnalyzer(project_root=Path(__file__).resolve().parents[2])


def build_local_data_analysis_section(parent: QWidget | None = None,
                                      authorize: Callable[[], None] | None = None,
                                      analyzer: Any = None) -> QWidget:
    """قسم «تحليل بيانات CSV محلي»: استيراد ملف + ثلاثة تحليلات + عرض نصي."""
    section = QWidget(parent)
    section.setObjectName("localDataAnalysisSection")
    layout = QVBoxLayout(section)
    layout.setContentsMargins(8, 8, 8, 8)

    hint = QLabel(
        "تحليل CSV محلي فقط: بلا شبكة ولا رفع بيانات؛ تُعرض إحصاءات مجمعة والارتباط لا يعني السببية. "
        "القراءة مقيدة بمجلد المشروع ومجلدات بيانات المستخدم المألوفة."
    )
    hint.setObjectName("workspaceCardHint")
    hint.setWordWrap(True)
    layout.addWidget(hint)

    path_row = QHBoxLayout()
    path_input = QLineEdit(section)
    path_input.setObjectName("dataAnalysisPathInput")
    path_input.setPlaceholderText("مسار ملف CSV...")
    browse = QPushButton("استعراض…", section)
    browse.setObjectName("dataAnalysisBrowseButton")

    def _browse() -> None:
        chosen, _filter = QFileDialog.getOpenFileName(section, "اختر ملف CSV", "", "CSV (*.csv);;كل الملفات (*)")
        if chosen:
            path_input.setText(chosen)

    browse.clicked.connect(lambda checked=False: _browse())
    path_row.addWidget(path_input, 1)
    path_row.addWidget(browse)
    layout.addLayout(path_row)

    cols_row = QHBoxLayout()
    value_col = QLineEdit(section); value_col.setObjectName("dataAnalysisValueColumn"); value_col.setPlaceholderText("عمود القيمة (رقمي)")
    group_col = QLineEdit(section); group_col.setObjectName("dataAnalysisGroupColumn"); group_col.setPlaceholderText("عمود المجموعة (للمقارنة)")
    cols_row.addWidget(value_col, 1)
    cols_row.addWidget(group_col, 1)
    layout.addLayout(cols_row)

    output = QPlainTextEdit(section)
    output.setObjectName("dataAnalysisOutput")
    output.setReadOnly(True)
    output.setMinimumHeight(220)
    output.setPlaceholderText("النتائج تظهر هنا بعد اختيار ملف وتشغيل تحليل.")

    def _run(kind: str) -> None:
        try:
            if authorize is not None:
                authorize()
            file_path = path_input.text().strip()
            if not file_path:
                output.setPlainText("اختر ملف CSV أولًا.")
                return
            engine = analyzer if analyzer is not None else _default_analyzer()
            if kind == "correlations":
                text = format_correlations(engine.correlations(file_path))
            elif kind == "distribution":
                column = value_col.text().strip()
                if not column:
                    output.setPlainText("اكتب اسم عمود القيمة الرقمية للتوزيع.")
                    return
                text = format_distribution(engine.distribution(file_path, column))
            else:
                group = group_col.text().strip()
                value = value_col.text().strip()
                if not group or not value:
                    output.setPlainText("اكتب عمود المجموعة وعمود القيمة للمقارنة.")
                    return
                text = format_group_compare(engine.group_compare(file_path, group, value))
            output.setPlainText(text)
        except Exception as exc:  # الحارس أو المحلل رفض — الرسالة الصريحة تُعرض
            output.setPlainText(f"⚠️ {type(exc).__name__}: {exc}")

    buttons_row = QHBoxLayout()
    for label, kind, name in (
        ("ارتباطات", "correlations", "dataAnalysisCorrButton"),
        ("توزيع عمود", "distribution", "dataAnalysisDistButton"),
        ("مقارنة مجموعات", "group_compare", "dataAnalysisGroupButton"),
    ):
        button = QPushButton(label, section)
        button.setObjectName(name)
        button.clicked.connect(lambda checked=False, k=kind: _run(k))
        buttons_row.addWidget(button)
    buttons_row.addStretch()
    layout.addLayout(buttons_row)
    layout.addWidget(output)

    section._run_analysis = _run  # noqa: SLF001 — نقطة وصول للاختبارات
    return section


__all__ = [
    "format_distribution", "format_correlations", "format_group_compare",
    "build_local_data_analysis_section",
]
