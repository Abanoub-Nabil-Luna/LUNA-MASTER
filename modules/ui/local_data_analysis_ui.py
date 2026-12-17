# -*- coding: utf-8 -*-
"""واجهة تحليل البيانات المحلية — نظام #16 (data_science).

قسم داخل صفحة الملفات: المستخدم يستورد CSV أو JSON أو Excel من جهازه، والتحليل يتم عبر
LunaDataAnalyzer الحالي (إحصاء صافٍ بلا numpy وبلا شبكة وبلا رفع صفوف)،
ويُعرض كنص عربي مع مدرج تكراري بمحارف █. بلا matplotlib ولا تبعيات جديدة.
بوابة authorize اختيارية تمرر من main لتعطيل التحليل في وضع الخصوصية الخاص.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Callable

from modules.ui.i18n import active_language, translate_text

from PySide6.QtWidgets import (QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                               QPlainTextEdit, QPushButton, QVBoxLayout,
                               QWidget)



def _tr(value: str) -> str:
    return translate_text(value, active_language())


def format_data_analysis_error(error: Any) -> str:
    """Translate known analyzer errors while leaving column names and unknown details verbatim."""
    message = str(error or "")
    column_prefix = "العمود غير موجود: "
    if message.startswith(column_prefix):
        return _tr(column_prefix) + message[len(column_prefix):]
    if message == "العمود يحتاج 5 قيم رقمية على الأقل للتوزيع.":
        return _tr(message)
    if message == "لا توجد قيم رقمية مقترنة بمجموعات غير فارغة.":
        return _tr(message)
    group_match = re.fullmatch(r"عدد المجموعات يتجاوز الحد \((\d+)\)\. (.+)", message)
    if group_match:
        return (_tr("عدد المجموعات يتجاوز الحد (") + group_match.group(1)
                + _tr("). صغّر البيانات أو حدد لاحقًا."))
    return _tr(message)


_BAR_WIDTH = 24


def _bar(count: int, max_count: int) -> str:
    """شريط █ متناسب — بلا ادعاء دقة أكبر من العدد المكتوب بجانبه."""
    if max_count <= 0 or count <= 0:
        return ""
    return "█" * max(1, round(count / max_count * _BAR_WIDTH))


def format_distribution(result: dict[str, Any]) -> str:
    """توزيع عمود: ملخص + مدرج تكراري نصي من histogram الحقيقي."""
    if not isinstance(result, dict) or "histogram" not in result:
        return _tr("نتيجة توزيع غير صالحة.")
    lines = [
        _tr("العمود: ") + str(result.get("column", "")) + _tr(" — عدد القيم الرقمية: ") + str(result.get("n", 0)),
        _tr("أدنى: ") + str(result.get("min")) + _tr(" · أعلى: ") + str(result.get("max"))
        + _tr(" · المتوسط: ") + str(result.get("mean")) + _tr(" · الوسيط: ") + str(result.get("median")),
        _tr("الأرباع: ") + " · ".join(f"{k}={v}" for k, v in (result.get("quantiles") or {}).items()),
        "",
    ]
    histogram = result.get("histogram") or []
    max_count = max((int(row.get("count", 0)) for row in histogram), default=0)
    for row in histogram:
        count = int(row.get("count", 0))
        lines.append(f"{row.get('bin', '')} — {count} {'| ' + _bar(count, max_count) if count else ''}")
    if result.get("truncated"):
        lines.append(_tr("تنبيه: العينة اقتُطعت عند السقف الآمن (5000 صف)."))
    lines.append(_tr(str(result.get("privacy", ""))))
    return "\n".join(lines)


def format_correlations(result: dict[str, Any]) -> str:
    """ارتباطات بيرسون: أقوى الاقترانات أولًا — مع رفض صريح للسببية."""
    if not isinstance(result, dict) or "pairs" not in result:
        return _tr("نتيجة ارتباطات غير صالحة.")
    strength_ar = {"strong": _tr("قوية"), "moderate": _tr("متوسطة"), "weak": _tr("ضعيفة")}
    lines = [_tr("الملف: ") + str(result.get("file", "")) + _tr(" — صفوف محللة: ")
             + str(result.get("rows_analyzed", 0)), ""]
    pairs = sorted(result.get("pairs") or [], key=lambda p: -abs(float(p.get("pearson_r", 0))))
    for pair in pairs[:20]:
        lines.append(
            f"{pair.get('a')} ↔ {pair.get('b')} — r={pair.get('pearson_r')} "
            f"({strength_ar.get(pair.get('strength'), pair.get('strength'))}) · n={pair.get('n')}"
        )
    if not pairs:
        lines.append(_tr("لا توجد أعمدة رقمية كافية (يلزم 3 قيم على الأقل لكل عمود)."))
    lines.append("")
    lines.append(_tr(str(result.get("note", ""))))
    if result.get("truncated"):
        lines.append(_tr("تنبيه: العينة اقتُطعت عند السقف الآمن (5000 صف)."))
    return "\n".join(lines)


def format_group_compare(result: dict[str, Any]) -> str:
    """مقارنة مجموعات: عدد/متوسط/وسيط/مدى لكل مجموعة — بلا صفوف فردية."""
    if not isinstance(result, dict) or "groups" not in result:
        return _tr("نتيجة مقارنة غير صالحة.")
    lines = [
        _tr("المجموعات حسب «") + str(result.get("group_column", "")) + _tr("» على «")
        + str(result.get("value_column", "")) + _tr("» — صفوف: ")
        + str(result.get("rows_analyzed", 0)), "",
    ]
    for group in result.get("groups") or []:
        lines.append(
            str(group.get("group")) + ": " + _tr("عدد=") + str(group.get("count"))
            + _tr(" · متوسط=") + str(group.get("mean")) + _tr(" · وسيط=") + str(group.get("median"))
            + _tr(" · مدى=[") + str(group.get("min"))
            + (", " if active_language() == "en" else "، ")
            + str(group.get("max")) + "]"
        )
    if result.get("truncated"):
        lines.append(_tr("تنبيه: العينة اقتُطعت عند السقف الآمن (5000 صف)."))
    lines.append(_tr(str(result.get("privacy", ""))))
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

    hint = QLabel(_tr(
        "تحليل بيانات محلي فقط (CSV أو JSON أو Excel): بلا شبكة ولا رفع بيانات؛ تُعرض إحصاءات مجمعة والارتباط لا يعني السببية. القراءة مقيدة بمجلد المشروع ومجلدات بيانات المستخدم المألوفة."
    ))
    hint.setObjectName("workspaceCardHint")
    hint.setWordWrap(True)
    layout.addWidget(hint)

    path_row = QHBoxLayout()
    path_input = QLineEdit(section)
    path_input.setObjectName("dataAnalysisPathInput")
    path_input.setPlaceholderText(_tr("مسار ملف CSV أو JSON أو Excel..."))
    browse = QPushButton(_tr("استعراض…"), section)
    browse.setObjectName("dataAnalysisBrowseButton")

    def _browse() -> None:
        chosen, _filter = QFileDialog.getOpenFileName(section, _tr("اختر ملف بيانات"), "", _tr("ملفات البيانات (*.csv *.json *.xlsx *.xlsm);;كل الملفات (*)"))
        if chosen:
            path_input.setText(chosen)

    browse.clicked.connect(lambda checked=False: _browse())
    path_row.addWidget(path_input, 1)
    path_row.addWidget(browse)
    layout.addLayout(path_row)

    cols_row = QHBoxLayout()
    value_col = QLineEdit(section); value_col.setObjectName("dataAnalysisValueColumn"); value_col.setPlaceholderText(_tr("عمود القيمة (رقمي)"))
    group_col = QLineEdit(section); group_col.setObjectName("dataAnalysisGroupColumn"); group_col.setPlaceholderText(_tr("عمود المجموعة (للمقارنة)"))
    cols_row.addWidget(value_col, 1)
    cols_row.addWidget(group_col, 1)
    layout.addLayout(cols_row)

    output = QPlainTextEdit(section)
    output.setObjectName("dataAnalysisOutput")
    output.setReadOnly(True)
    output.setMinimumHeight(220)
    output.setPlaceholderText(_tr("النتائج تظهر هنا بعد اختيار ملف وتشغيل تحليل."))

    def _run(kind: str) -> None:
        try:
            if authorize is not None:
                authorize()
            file_path = path_input.text().strip()
            if not file_path:
                output.setPlainText(_tr("اختر ملف بيانات أولًا."))
                return
            engine = analyzer if analyzer is not None else _default_analyzer()
            if kind == "correlations":
                text = format_correlations(engine.correlations(file_path))
            elif kind == "distribution":
                column = value_col.text().strip()
                if not column:
                    output.setPlainText(_tr("اكتب اسم عمود القيمة الرقمية للتوزيع."))
                    return
                text = format_distribution(engine.distribution(file_path, column))
            else:
                group = group_col.text().strip()
                value = value_col.text().strip()
                if not group or not value:
                    output.setPlainText(_tr("اكتب عمود المجموعة وعمود القيمة للمقارنة."))
                    return
                text = format_group_compare(engine.group_compare(file_path, group, value))
            output.setPlainText(text)
        except Exception as exc:  # الحارس أو المحلل رفض — الرسالة الصريحة تُعرض
            output.setPlainText(f"⚠️ {type(exc).__name__}: {format_data_analysis_error(exc)}")

    buttons_row = QHBoxLayout()
    for label, kind, name in (
        (_tr("ارتباطات"), "correlations", "dataAnalysisCorrButton"),
        (_tr("توزيع عمود"), "distribution", "dataAnalysisDistButton"),
        (_tr("مقارنة مجموعات"), "group_compare", "dataAnalysisGroupButton"),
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
    "format_distribution", "format_correlations", "format_group_compare", "format_data_analysis_error",
    "build_local_data_analysis_section",
]
