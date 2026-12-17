# -*- coding: utf-8 -*-
"""اختبارات تباعد مجموعات الأرقام — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_digit_group_spacing.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_digit_group_spacing", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_seven_digits(mod):
    assert mod.group_digits("1234567") == "1 234 567"


def test_three_unchanged(mod):
    assert mod.group_digits("123") == "123"


def test_two_unchanged(mod):
    assert mod.group_digits("12") == "12"


def test_four_splits(mod):
    assert mod.group_digits("1234") == "1 234"


def test_six_splits(mod):
    assert mod.group_digits("123456") == "123 456"


def test_nine_splits(mod):
    assert mod.group_digits("123456789") == "123 456 789"


def test_digits_order_preserved(mod):
    out = mod.group_digits("9876543")
    assert out.replace(" ", "") == "9876543"


def test_single_space_separator(mod):
    out = mod.group_digits("1234567")
    assert "  " not in out


def test_zero_padding_kept(mod):
    assert mod.group_digits("0012") == "0 012"


def test_reject_empty(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.group_digits("")


def test_reject_letters(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.group_digits("12a4")


def test_reject_arabic_indic_digits(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.group_digits("\u0661\u0662\u0663")


def test_reject_spaces_inside(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.group_digits("12 34")


def test_reject_non_str(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.group_digits(1234)


def test_error_is_value_error(mod):
    assert issubclass(mod.DigitGroupError, ValueError)
