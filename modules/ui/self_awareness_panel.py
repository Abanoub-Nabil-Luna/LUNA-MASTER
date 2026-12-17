# -*- coding: utf-8 -*-
"""لوحة الوعي الذاتي — بند «قبول تشغيلي حي» في سجل التدقيق (نظام 60).

لوحة عرض قراءة فقط تجمع ثلاثة مصادر: حالة الأنظمة من loky_system_registry
(الملخص والصفوف الحية)، وآخر أسطر سجل الأخطاء من loky_error_log (قراءة
tail منقّية من الأسرار فقط — بلا كتابة ولا مسح)، ومقاييس المراقبة عبر
مزود يُحقن عند توفره (اللوحة لا تُنشئ أي مخزن قياسات بنفسها). كل مزود
قابل للحقن للاختبارات، والافتراضيات تُستورد بتكاسل وآمنة، وفشل أي مصدر
يُعرض سطرًا «غير متاحة» معزولًا دون إسقاط اللوحة كلها. بلا شبكة إطلاقًا.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from PySide6.QtWidgets import QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

PANEL_OBJECT_NAME = "selfAwarenessPanel"
OUTPUT_OBJECT_NAME = "selfAwarenessOutput"
REFRESH_OBJECT_NAME = "selfAwarenessRefreshButton"
MAX_ERROR_LINES = 12
MAX_LIVE_ROWS = 12

__all__ = [
    "PANEL_OBJECT_NAME",
    "OUTPUT_OBJECT_NAME",
    "SelfAwarenessPanel",
    "build_self_awareness_panel",
]


def _import_first(module_names: tuple[str, ...]):
    """أول وحدة متاحة من مرشحات مسارين (flat عبر pythonpath أو الحزمة)."""
    import importlib

    for name in module_names:
        try:
            return importlib.import_module(name)
        except Exception:
            continue
    return None


def _default_project_root() -> Path:
    """جذر المستودع المفترض: أقرب أب يحوي main.py، وإلا المجلد الحالي."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "main.py").is_file():
            return parent
    return Path.cwd()


def _default_systems_provider() -> dict[str, Any]:
    """حالة الأنظمة من سجل LOKY: ملخص + صفوف حية (قراءة فقط)."""
    module = _import_first((
        "loky_system_registry",
        "modules.core.core_foundation.loky_system_registry",
    ))
    if module is None:
        return {"available": False, "reason": "وحدة سجل الأنظمة غير متاحة."}
    try:
        overview = dict(module.summary() or {})
        rows = [dict(row) for row in module.live_runtime_rows()]
        live_count = int(module.live_runtime_count())
    except Exception as exc:
        return {"available": False, "reason": type(exc).__name__}
    return {
        "available": True,
        "total": overview.get("total", 0),
        "runtime_connected": overview.get("runtime_connected", 0),
        "live_count": live_count,
        "live_rows": [
            {
                "number": row.get("number"),
                "name_ar": row.get("name_ar"),
                "implementation_state": row.get("implementation_state"),
                "live_connected": bool(row.get("live_connected")),
            }
            for row in rows[:MAX_LIVE_ROWS]
        ],
    }


def _default_errors_provider() -> dict[str, Any]:
    """آخر أسطر سجل الأخطاء عبر ErrorLog.tail — قراءة فقط منقّية من الأسرار."""
    module = _import_first((
        "loky_error_log",
        "modules.core.core_foundation.loky_error_log",
    ))
    if module is None:
        return {"available": False, "reason": "وحدة سجل الأخطاء غير متاحة."}
    try:
        text = module.ErrorLog(_default_project_root()).tail(MAX_ERROR_LINES)
    except Exception as exc:
        return {"available": False, "reason": type(exc).__name__}
    return {
        "available": True,
        "tail": str(text or "").strip() or "سجل الأخطاء فارغ.",
    }


def _default_metrics_provider() -> dict[str, Any]:
    """بلا مزود قياسات محقون تعرض اللوحة «غير متاحة» — لا تُنشئ مخازن كتابة."""
    return {"available": False, "reason": "لا مزود قياسات محقون؛ اللوحة قراءة فقط."}


class SelfAwarenessPanel(QWidget):
    """لوحة قراءة فقط: سجل الأنظمة + آخر الأخطاء + المقاييس بمزودين قابلين للحقن."""

    def __init__(
        self,
        parent=None,
        *,
        systems_provider: Callable[[], dict[str, Any]] | None = None,
        errors_provider: Callable[[], dict[str, Any]] | None = None,
        metrics_provider: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName(PANEL_OBJECT_NAME)
        self._systems_provider = systems_provider or _default_systems_provider
        self._errors_provider = errors_provider or _default_errors_provider
        self._metrics_provider = metrics_provider or _default_metrics_provider
        layout = QVBoxLayout(self)
        self._output = QPlainTextEdit(self)
        self._output.setObjectName(OUTPUT_OBJECT_NAME)
        self._output.setReadOnly(True)
        self._output.setPlaceholderText("اضغط «تحديث» لجمع حالة اللوحة من مصادرها.")
        layout.addWidget(self._output)
        refresh_button = QPushButton("تحديث", self)
        refresh_button.setObjectName(REFRESH_OBJECT_NAME)
        refresh_button.clicked.connect(lambda checked=False: self.refresh())
        layout.addWidget(refresh_button)

    def snapshot(self) -> dict[str, Any]:
        """يجمع المصادر الثلاثة معزولًا: فشل مزود لا يُسقط بقية الأقسام."""
        sections: dict[str, Any] = {}
        for key, provider in (
            ("systems", self._systems_provider),
            ("errors", self._errors_provider),
            ("metrics", self._metrics_provider),
        ):
            try:
                sections[key] = provider() or {"available": False}
            except Exception as exc:
                sections[key] = {"available": False, "reason": type(exc).__name__}
        sections["generated_at"] = datetime.now(timezone.utc).isoformat()
        return sections

    def render(self, sections: dict[str, Any]) -> str:
        """نص عربي قابل للعرض من قاموس snapshot — دالة نقية تُختبر بلا واجهة."""
        lines = [
            "لوحة الوعي الذاتي (قراءة فقط) — " + str(sections.get("generated_at", "?")),
            "",
        ]
        systems = sections.get("systems") or {}
        if systems.get("available"):
            lines.append(
                "الأنظمة: الإجمالي " + str(systems.get("total", "?"))
                + " | متصل وقت التشغيل " + str(systems.get("runtime_connected", "?"))
                + " | حي مسجل " + str(systems.get("live_count", "?"))
            )
            for row in systems.get("live_rows") or []:
                state = "حية" if row.get("live_connected") else "غير حية"
                lines.append(
                    "  · #" + str(row.get("number")) + " " + str(row.get("name_ar"))
                    + " — " + str(row.get("implementation_state")) + " — " + state
                )
        else:
            lines.append("الأنظمة: غير متاحة (" + str(systems.get("reason", "")) + ")")
        lines.append("")
        errors = sections.get("errors") or {}
        if errors.get("available"):
            lines.append("آخر الأخطاء (قراءة فقط):")
            kept = 0
            for line in str(errors.get("tail", "")).splitlines():
                if kept >= MAX_ERROR_LINES:
                    break
                if line.strip():
                    lines.append("  | " + line.strip())
                    kept += 1
        else:
            lines.append("آخر الأخطاء: غير متاحة (" + str(errors.get("reason", "")) + ")")
        lines.append("")
        metrics = sections.get("metrics") or {}
        if metrics.get("available"):
            lines.append("مقاييس المراقبة: " + str(metrics.get("summary", "")))
        else:
            lines.append("مقاييس المراقبة: غير متاحة (" + str(metrics.get("reason", "")) + ")")
        lines.append("")
        lines.append("الخصوصية: عرض محلي فقط، بلا شبكة ولا كتابة على أي مصدر.")
        return "\n".join(lines)

    def refresh(self) -> str:
        """يجمع اللقطة ويعرضها؛ يعيد النص المعروض لتسهيل الاختبار."""
        text = self.render(self.snapshot())
        self._output.setPlainText(text)
        return text


def build_self_awareness_panel(parent=None, **providers) -> SelfAwarenessPanel:
    """نقطة إنشاء ملائمة للاستخدام من صفحة الواجهة."""
    return SelfAwarenessPanel(parent, **providers)
