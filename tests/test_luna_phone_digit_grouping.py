# -*- coding: utf-8 -*-
"""اختبارات تجميع أرقام الهواتف (luna_phone_digit_grouping) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_phone_digit_grouping.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_phone_digit_grouping", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_default_3_4_4(mod):
    assert mod.format_groups("01012345678") == "010 1234 5678"


def test_custom_groups(mod):
    assert mod.format_groups("12345", (2, 3)) == "12 345"


def test_single_group(mod):
    assert mod.format_groups("1234", (4,)) == "1234"


def test_arabic_indic_conversion(mod):
    assert mod.to_ascii_digits("٠١٠") == "010"
    assert mod.to_ascii_digits("٥٥") == "55"


def test_conversion_keeps_other_chars(mod):
    assert mod.to_ascii_digits("رقم ٥ داخلي") == "رقم 5 داخلي"


def test_format_phone_converts_then_groups(mod):
    assert mod.format_phone("٠١٠١٢٣٤٥٦٧٨") == "010 1234 5678"


def test_reject_letters(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("010x234")


def test_reject_arabic_indic_direct(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("٠١٠")


def test_reject_empty_digits(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("")


def test_reject_length_mismatch(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("123", (3, 4, 4))


def test_mismatch_message_has_lengths(mod):
    with pytest.raises(mod.DigitGroupError) as excinfo:
        mod.format_groups("12", (3,))
    assert "2" in str(excinfo.value) and "3" in str(excinfo.value)


def test_reject_empty_groups(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("123", ())


def test_reject_zero_group(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("123", (0, 3))


def test_reject_bool_group(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups("123", (True, 2))


def test_reject_non_string(mod):
    with pytest.raises(mod.DigitGroupError):
        mod.to_ascii_digits(5)
    with pytest.raises(mod.DigitGroupError):
        mod.format_groups(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.DigitGroupError, ValueError)
