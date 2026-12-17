# -*- coding: utf-8 -*-
"""اختبارات luna_zero_pad_time — عقد الحشو والتوقيت محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_zero_pad_time.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_zero_pad_time", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_zero_pad_basic(mod):
    assert mod.zero_pad(5) == "05"
    assert mod.zero_pad(0) == "00"
    assert mod.zero_pad(42) == "42"


def test_zero_pad_width3(mod):
    assert mod.zero_pad(7, 3) == "007"


def test_zero_pad_overflow_kept(mod):
    assert mod.zero_pad(123, 2) == "123"


def test_zero_pad_negative_rejected(mod):
    with pytest.raises(mod.ZeroPadTimeError) as ei:
        mod.zero_pad(-1)
    assert "سالبة" in str(ei.value)


def test_zero_pad_bool_rejected(mod):
    with pytest.raises(mod.ZeroPadTimeError):
        mod.zero_pad(True)


def test_zero_pad_bad_width(mod):
    for bad in (0, 7, "2", 2.0):
        with pytest.raises(mod.ZeroPadTimeError):
            mod.zero_pad(5, bad)


def test_time_hhmm(mod):
    assert mod.zero_pad_time(9, 5) == "09:05"
    assert mod.zero_pad_time(23, 59) == "23:59"


def test_time_hhmmss(mod):
    assert mod.zero_pad_time(9, 5, 3) == "09:05:03"
    assert mod.zero_pad_time(0, 0, 0) == "00:00:00"


def test_time_hours_range(mod):
    with pytest.raises(mod.ZeroPadTimeError) as ei:
        mod.zero_pad_time(24, 0)
    assert "خارج المدى" in str(ei.value)


def test_time_minutes_range(mod):
    with pytest.raises(mod.ZeroPadTimeError):
        mod.zero_pad_time(10, 60)


def test_time_seconds_range(mod):
    with pytest.raises(mod.ZeroPadTimeError):
        mod.zero_pad_time(10, 10, -1)


def test_time_type_error(mod):
    for args in ((1.0, 5), (10, True), (1, 2, "3")):
        with pytest.raises(mod.ZeroPadTimeError):
            mod.zero_pad_time(*args)
