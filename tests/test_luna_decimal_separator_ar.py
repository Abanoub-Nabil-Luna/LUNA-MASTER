# -*- coding: utf-8 -*-
"""اختبارات فاصل العشري (luna_decimal_separator_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_decimal_separator_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_decimal_separator_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_arabic_separator_char(mod):
    assert mod.ARABIC_DECIMAL == "٫"


def test_dot_converted(mod):
    assert mod.unify_decimal_separator("1.5") == "1٫5"


def test_arabic_kept(mod):
    assert mod.unify_decimal_separator("1٫5") == "1٫5"


def test_integer_unchanged(mod):
    assert mod.unify_decimal_separator("12") == "12"


def test_text_without_numbers_unchanged(mod):
    assert mod.unify_decimal_separator("بلا أرقام") == "بلا أرقام"


def test_mixed_text(mod):
    assert mod.unify_decimal_separator("وزن 2.5 كجم") == "وزن 2٫5 كجم"


def test_count_one(mod):
    assert mod.count_separators("1.5") == 1


def test_count_two(mod):
    assert mod.count_separators("1.5.2") == 2


def test_count_mixed_types(mod):
    assert mod.count_separators("1.5٫2") == 2


def test_count_zero(mod):
    assert mod.count_separators("١٢٣") == 0


def test_reject_two_separators(mod):
    with pytest.raises(mod.DecimalSeparatorError):
        mod.unify_decimal_separator("1.5.2")


def test_message_mentions_count(mod):
    with pytest.raises(mod.DecimalSeparatorError) as excinfo:
        mod.unify_decimal_separator("1.٫5")
    assert "2" in str(excinfo.value)


def test_count_empty(mod):
    assert mod.count_separators("") == 0


def test_unify_empty(mod):
    assert mod.unify_decimal_separator("") == ""


def test_reject_non_string_unify(mod):
    with pytest.raises(mod.DecimalSeparatorError):
        mod.unify_decimal_separator(None)


def test_reject_non_string_count(mod):
    with pytest.raises(mod.DecimalSeparatorError):
        mod.count_separators(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.DecimalSeparatorError, ValueError)
