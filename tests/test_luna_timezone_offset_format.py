# -*- coding: utf-8 -*-
"""اختبارات تنسيق إزاحة التوقيت (luna_timezone_offset_format) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_timezone_offset_format.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_timezone_offset_format", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_max_minutes(mod):
    assert mod.MAX_MINUTES == 840


def test_plus_330(mod):
    assert mod.format_offset(330) == "+05:30"


def test_minus_120(mod):
    assert mod.format_offset(-120) == "-02:00"


def test_zero_plus_sign(mod):
    assert mod.format_offset(0) == "+00:00"


def test_plus_60(mod):
    assert mod.format_offset(60) == "+01:00"


def test_minus_60(mod):
    assert mod.format_offset(-60) == "-01:00"


def test_max_positive(mod):
    assert mod.format_offset(840) == "+14:00"


def test_max_negative(mod):
    assert mod.format_offset(-840) == "-14:00"


def test_partial_hour(mod):
    assert mod.format_offset(95) == "+01:35"


def test_zero_padded_minutes(mod):
    assert mod.format_offset(61) == "+01:01"


def test_reject_841(mod):
    with pytest.raises(mod.OffsetFormatError):
        mod.format_offset(841)


def test_reject_minus_841(mod):
    with pytest.raises(mod.OffsetFormatError):
        mod.format_offset(-841)


def test_message_mentions_range(mod):
    with pytest.raises(mod.OffsetFormatError) as excinfo:
        mod.format_offset(900)
    assert "-840..840" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.OffsetFormatError):
        mod.format_offset(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.OffsetFormatError):
        mod.format_offset("120")


def test_error_is_value_error(mod):
    assert issubclass(mod.OffsetFormatError, ValueError)
