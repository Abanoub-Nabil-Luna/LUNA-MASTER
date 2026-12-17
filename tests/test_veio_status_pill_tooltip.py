# -*- coding: utf-8 -*-
"""اختبارات تلميح حبة الحالة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_status_pill_tooltip.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_status_pill_tooltip", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_statuses_defined(mod):
    assert set(mod.STATUS_TOOLTIPS.keys()) == {"ok", "warn", "error", "idle"}


def test_ok_tooltip(mod):
    assert mod.status_tooltip("ok") == "جاهز — كل شيء بخير"


def test_warn_tooltip(mod):
    assert mod.status_tooltip("warn") == "تنبيه — يحتاج انتباهك"


def test_error_tooltip(mod):
    assert mod.status_tooltip("error") == "خطأ — يحتاج تدخلًا"


def test_idle_tooltip(mod):
    assert mod.status_tooltip("idle") == "خامل — لا نشاط حاليًا"


def test_result_from_table_only(mod):
    for key in mod.STATUS_TOOLTIPS:
        assert mod.status_tooltip(key) == mod.STATUS_TOOLTIPS[key]


def test_reject_unknown_status(mod):
    with pytest.raises(mod.StatusTooltipError):
        mod.status_tooltip("busy")


def test_unknown_message_includes_code(mod):
    with pytest.raises(mod.StatusTooltipError) as excinfo:
        mod.status_tooltip("busy")
    assert "busy" in str(excinfo.value)


def test_reject_empty_status(mod):
    with pytest.raises(mod.StatusTooltipError):
        mod.status_tooltip("")


def test_reject_non_str(mod):
    with pytest.raises(mod.StatusTooltipError):
        mod.status_tooltip(3)


def test_reject_bool(mod):
    with pytest.raises(mod.StatusTooltipError):
        mod.status_tooltip(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.StatusTooltipError, ValueError)
