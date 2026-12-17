# -*- coding: utf-8 -*-
"""اختبارات جدول الروماني (luna_roman_numeral_table) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_roman_numeral_table.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_roman_numeral_table", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_table_size(mod):
    assert len(mod.ROMAN_NUMERALS) == 20


def test_one(mod):
    assert mod.roman_numeral(1) == "I"


def test_four_subtractive(mod):
    assert mod.roman_numeral(4) == "IV"


def test_five(mod):
    assert mod.roman_numeral(5) == "V"


def test_nine_subtractive(mod):
    assert mod.roman_numeral(9) == "IX"


def test_ten(mod):
    assert mod.roman_numeral(10) == "X"


def test_fourteen(mod):
    assert mod.roman_numeral(14) == "XIV"


def test_twenty(mod):
    assert mod.roman_numeral(20) == "XX"


def test_all_from_table(mod):
    for number, roman in mod.ROMAN_NUMERALS.items():
        assert mod.roman_numeral(number) == roman


def test_supported_range(mod):
    for number in range(1, 21):
        assert mod.is_supported_roman(number) is True


def test_unsupported_zero(mod):
    assert mod.is_supported_roman(0) is False


def test_unsupported_twenty_one(mod):
    assert mod.is_supported_roman(21) is False


def test_reject_zero(mod):
    with pytest.raises(mod.RomanTableError):
        mod.roman_numeral(0)


def test_reject_twenty_one(mod):
    with pytest.raises(mod.RomanTableError):
        mod.roman_numeral(21)


def test_message_mentions_range(mod):
    with pytest.raises(mod.RomanTableError) as excinfo:
        mod.roman_numeral(50)
    assert "1..20" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.RomanTableError):
        mod.roman_numeral(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.RomanTableError):
        mod.roman_numeral("X")


def test_error_is_value_error(mod):
    assert issubclass(mod.RomanTableError, ValueError)
