# -*- coding: utf-8 -*-
"""اختبارات ساعة 12 (luna_time_12h_suffix_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_time_12h_suffix_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_time_12h_suffix_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_midnight_is_12_am(mod):
    result = mod.to_12h(0, 5)
    assert result == {"hour12": 12, "suffix": "ص", "text": "12:05 ص"}


def test_morning(mod):
    result = mod.to_12h(9, 30)
    assert result["hour12"] == 9 and result["suffix"] == "ص"
    assert result["text"] == "9:30 ص"


def test_noon_is_12_pm(mod):
    result = mod.to_12h(12, 0)
    assert result == {"hour12": 12, "suffix": "م", "text": "12:00 م"}


def test_afternoon(mod):
    result = mod.to_12h(13, 5)
    assert result["hour12"] == 1 and result["suffix"] == "م"
    assert result["text"] == "1:05 م"


def test_late_night(mod):
    result = mod.to_12h(23, 59)
    assert result["hour12"] == 11 and result["suffix"] == "م"
    assert result["text"] == "11:59 م"


def test_minute_zero_padded(mod):
    assert mod.to_12h(7, 3)["text"] == "7:03 ص"


def test_hour12_always_in_range(mod):
    for hour in range(24):
        assert 1 <= mod.to_12h(hour)["hour12"] <= 12


def test_reject_hour_24(mod):
    with pytest.raises(mod.Time12Error):
        mod.to_12h(24)


def test_reject_negative_hour(mod):
    with pytest.raises(mod.Time12Error):
        mod.to_12h(-1)


def test_reject_minute_60(mod):
    with pytest.raises(mod.Time12Error):
        mod.to_12h(10, 60)


def test_reject_bool_hour(mod):
    with pytest.raises(mod.Time12Error):
        mod.to_12h(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.Time12Error):
        mod.to_12h("9")
    with pytest.raises(mod.Time12Error):
        mod.to_12h(9, 5.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.Time12Error, ValueError)
