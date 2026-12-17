# -*- coding: utf-8 -*-
"""اختبارات تنسيق مفاتيح القوائم (luna_menu_accelerator_format) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_menu_accelerator_format.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_menu_accelerator_format", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_format_basic(mod):
    assert mod.format_menu_item("حفظ", "Ctrl+S") == "حفظ\tCtrl+S"


def test_format_strips_sides(mod):
    assert mod.format_menu_item("  حفظ  ", "  Ctrl+S  ") == "حفظ\tCtrl+S"


def test_separator_is_tab(mod):
    assert mod.SEPARATOR == "\t"


def test_split_basic(mod):
    assert mod.split_menu_item("حفظ\tCtrl+S") == ("حفظ", "Ctrl+S")


def test_split_strips_sides(mod):
    assert mod.split_menu_item(" حفظ \t Ctrl+S ") == ("حفظ", "Ctrl+S")


def test_roundtrip(mod):
    original = mod.format_menu_item("نسخ", "Ctrl+C")
    label, accel = mod.split_menu_item(original)
    assert (label, accel) == ("نسخ", "Ctrl+C")


def test_reject_empty_label(mod):
    with pytest.raises(mod.MenuFormatError):
        mod.format_menu_item("   ", "Ctrl+S")


def test_reject_empty_accelerator(mod):
    with pytest.raises(mod.MenuFormatError):
        mod.format_menu_item("حفظ", "")


def test_reject_non_string_label(mod):
    with pytest.raises(mod.MenuFormatError):
        mod.format_menu_item(5, "Ctrl+S")


def test_reject_no_separator(mod):
    with pytest.raises(mod.MenuFormatError):
        mod.split_menu_item("حفظ Ctrl+S")


def test_reject_double_separator(mod):
    with pytest.raises(mod.MenuFormatError):
        mod.split_menu_item("حفظ\t\tCtrl+S")


def test_message_mentions_tab(mod):
    with pytest.raises(mod.MenuFormatError) as excinfo:
        mod.split_menu_item("بلا جدولة")
    assert "جدولة" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.MenuFormatError, ValueError)
