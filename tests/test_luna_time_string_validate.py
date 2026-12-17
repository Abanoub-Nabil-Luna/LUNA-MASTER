# -*- coding: utf-8 -*-
"""اختبارات تحقق نص الوقت — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_time_string_validate.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_time_string_validate", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_morning_valid(mod):
    assert mod.parse_time_string("09:30") == {"valid": True, "hour": 9, "minute": 30}


def test_midnight_valid(mod):
    assert mod.parse_time_string("00:00")["valid"] is True


def test_last_minute_valid(mod):
    assert mod.parse_time_string("23:59")["valid"] is True


def test_hour_24_invalid(mod):
    assert mod.parse_time_string("24:00")["valid"] is False


def test_minute_60_invalid(mod):
    assert mod.parse_time_string("12:60")["valid"] is False


def test_single_digit_hour_invalid(mod):
    assert mod.parse_time_string("9:30")["valid"] is False


def test_single_digit_minute_invalid(mod):
    assert mod.parse_time_string("09:5")["valid"] is False


def test_no_colon_invalid(mod):
    assert mod.parse_time_string("0930")["valid"] is False


def test_two_colons_invalid(mod):
    assert mod.parse_time_string("09:30:00")["valid"] is False


def test_letters_invalid(mod):
    assert mod.parse_time_string("ab:cd")["valid"] is False


def test_invalid_has_none_values(mod):
    result = mod.parse_time_string("24:00")
    assert result["hour"] is None and result["minute"] is None


def test_empty_invalid(mod):
    assert mod.parse_time_string("")["valid"] is False


def test_reject_non_str(mod):
    with pytest.raises(mod.TimeValidateError):
        mod.parse_time_string(930)


def test_reject_none(mod):
    with pytest.raises(mod.TimeValidateError):
        mod.parse_time_string(None)


def test_reject_bool(mod):
    with pytest.raises(mod.TimeValidateError):
        mod.parse_time_string(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.TimeValidateError, ValueError)
