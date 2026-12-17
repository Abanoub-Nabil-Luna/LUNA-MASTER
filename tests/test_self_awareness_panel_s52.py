# -*- coding: utf-8 -*-
"""اختبارات لوحة الوعي الذاتي — بند «قبول تشغيلي حي» (سجل النظام 60).

بناء offscreen بمزيفات كاملة للمصادر الثلاثة: بلا ملفات ولا شبكة ولا
كتابة على أي سجل حقيقي؛ فشل أي مزود يظهر سطرًا «غير متاحة» معزولًا.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

ROOT = Path(__file__).resolve().parents[1]
for _p in (ROOT, ROOT / "modules" / "core", ROOT / "modules" / "ui"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from modules.ui.self_awareness_panel import (  # noqa: E402
    OUTPUT_OBJECT_NAME,
    PANEL_OBJECT_NAME,
    SelfAwarenessPanel,
    build_self_awareness_panel,
)

SYSTEMS_FAKE = {
    "available": True,
    "total": 60,
    "runtime_connected": 7,
    "live_count": 2,
    "live_rows": [
        {
            "number": 30,
            "name_ar": "ضمان الجودة quality_assurance",
            "implementation_state": "partial",
            "live_connected": True,
        },
        {
            "number": 60,
            "name_ar": "الوعي الذاتي self_awareness_dashboard",
            "implementation_state": "partial",
            "live_connected": False,
        },
    ],
}
ERRORS_FAKE = {
    "available": True,
    "tail": "خطأ مزيف: ConnectionResetError على منفذ محجوز للتجربة",
}
METRICS_UNAVAILABLE = {"available": False, "reason": "لا مخازن تُنشأ في الاختبار"}


@pytest.fixture()
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _panel(**overrides):
    providers = {
        "systems_provider": lambda: SYSTEMS_FAKE,
        "errors_provider": lambda: ERRORS_FAKE,
        "metrics_provider": lambda: METRICS_UNAVAILABLE,
    }
    providers.update(overrides)
    return build_self_awareness_panel(**providers)


def test_snapshot_has_isolated_sections(qapp):
    snap = _panel().snapshot()
    assert set(snap) >= {"systems", "errors", "metrics", "generated_at"}
    assert snap["systems"]["available"] is True
    assert snap["errors"]["available"] is True
    assert snap["metrics"]["available"] is False


def test_render_shows_systems_errors_and_privacy(qapp):
    text = _panel().refresh()
    assert "لوحة الوعي الذاتي" in text
    assert "quality_assurance" in text
    assert "خطأ مزيف" in text
    assert "غير متاحة" in text  # قسم المقاييس غير المحقون
    assert "بلا شبكة" in text
    assert "حية" in text and "غير حية" in text


def test_output_readonly_and_object_names(qapp):
    from PySide6.QtWidgets import QPlainTextEdit

    panel = _panel()
    assert panel.objectName() == PANEL_OBJECT_NAME
    output = panel.findChild(QPlainTextEdit, OUTPUT_OBJECT_NAME)
    assert output is not None
    assert output.isReadOnly() is True


def test_provider_failure_is_isolated(qapp):
    def boom():
        raise RuntimeError("انفجار مزيف")

    text = _panel(systems_provider=boom).refresh()
    assert "غير متاحة" in text
    assert "RuntimeError" in text
    assert "خطأ مزيف" in text  # بقية المصادر بقيت سليمة
    assert "quality_assurance" not in text  # قسم الأنظمة هو الذي سقط


def test_render_is_pure_and_reusable(qapp):
    panel = _panel()
    snap = panel.snapshot()
    first = panel.render(snap)
    second = panel.render(snap)
    assert first == second  # نفس اللقطة تعطي النص نفسه بلا حالة خفية
    assert "الخصوصية" in first


def test_default_providers_degrade_gracefully(qapp):
    panel = SelfAwarenessPanel()  # افتراضيات كسولة: بلا حقن وبلا أي كتابة
    snap = panel.snapshot()
    assert snap["metrics"]["available"] is False
    assert "available" in snap["systems"]
    assert "available" in snap["errors"]
