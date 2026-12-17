# -*- coding: utf-8 -*-
"""اختبارات حشو الأصفار (luna_zero_padding) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_zero_padding.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_zero_padding", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_width_bounds(mod):
    assert mod.MIN_WIDTH == 1
    assert mod.MAX_WIDTH == 8


def test_pad_single_digit(mod):
    assert mod.pad_number("7", 3) == "007"


def test_exact_width_unchanged(mod):
    assert mod.pad_number("42", 2) == "42"


def test_pad_two_digits(mod):
    assert mod.pad_number("42", 4) == "0042"


def test_pad_zero_value(mod):
    assert mod.pad_number("0", 3) == "000"


def test_pad_width_one(mod):
    assert mod.pad_number("5", 1) == "5"


def test_pad_max_width(mod):
    assert mod.pad_number("123", 8) == "00000123"


def test_all_digits_accepted(mod):
    assert mod.pad_number("90210", 6) == "090210"


def test_reject_longer_than_width(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("123", 2)


def test_reject_letter_in_value(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("7a", 3)


def test_reject_arabic_digit_value(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("٧", 3)


def test_reject_empty_value(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("", 3)


def test_reject_spaces_value(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number(" 7", 3)


def test_reject_width_zero(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("7", 0)


def test_reject_width_nine(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("7", 9)


def test_message_mentions_width_range(mod):
    with pytest.raises(mod.ZeroPaddingError) as excinfo:
        mod.pad_number("7", 12)
    assert "1..8" in str(excinfo.value)


def test_reject_bool_width(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number("7", True)


def test_reject_non_string_value(mod):
    with pytest.raises(mod.ZeroPaddingError):
        mod.pad_number(7, 3)


def test_error_is_value_error(mod):
    assert issubclass(mod.ZeroPaddingError, ValueError)
