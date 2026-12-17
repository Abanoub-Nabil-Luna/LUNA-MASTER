# -*- coding: utf-8 -*-
"""اختبارات منسّق المدد (veio_duration_formatter_ms) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_duration_formatter_ms.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_duration_formatter_ms", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_zero(mod):
    assert mod.format_duration(0) == "0 م.ث"


def test_milliseconds(mod):
    assert mod.format_duration(1) == "1 م.ث"
    assert mod.format_duration(999) == "999 م.ث"


def test_whole_second(mod):
    assert mod.format_duration(1000) == "1 ث"


def test_fractional_second(mod):
    assert mod.format_duration(1500) == "1.5 ث"
    assert mod.format_duration(1250) == "1.3 ث"


def test_just_under_minute_stays_seconds(mod):
    assert mod.format_duration(59_999) == "60 ث"


def test_minutes(mod):
    assert mod.format_duration(60_000) == "1 د"
    assert mod.format_duration(90_000) == "1 د 30 ث"


def test_hours_with_zero_minute_dropped(mod):
    assert mod.format_duration(3_600_000) == "1 س"
    assert mod.format_duration(3_660_000) == "1 س 1 د"


def test_hours_minutes_seconds(mod):
    assert mod.format_duration(3_723_000) == "1 س 2 د 3 ث"


def test_days(mod):
    assert mod.format_duration(86_400_000) == "1 ي"
    assert mod.format_duration(90_000_000) == "1 ي 1 س"


def test_day_with_minute_only(mod):
    assert mod.format_duration(86_400_000 + 120_000) == "1 ي 2 د"


def test_deterministic(mod):
    assert mod.format_duration(123_456_789) == mod.format_duration(123_456_789)


def test_reject_negative(mod):
    with pytest.raises(mod.DurationError):
        mod.format_duration(-5)


def test_reject_bool(mod):
    with pytest.raises(mod.DurationError):
        mod.format_duration(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.DurationError):
        mod.format_duration(1.5)
    with pytest.raises(mod.DurationError):
        mod.format_duration("100")


def test_error_is_value_error(mod):
    assert issubclass(mod.DurationError, ValueError)
