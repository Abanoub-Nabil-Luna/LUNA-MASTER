# -*- coding: utf-8 -*-
"""اختبارات تحية الوقت (luna_time_of_day_greeting) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_time_of_day_greeting.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_time_of_day_greeting", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bounds_table_size(mod):
    assert len(mod.GREETING_BOUNDS) == 5


def test_midnight_calm(mod):
    assert mod.greeting_for_hour(0) == "ليلة هادئة"


def test_boundary_4_5(mod):
    assert mod.greeting_for_hour(4) == "ليلة هادئة"
    assert mod.greeting_for_hour(5) == "صباح الخير"


def test_morning(mod):
    assert mod.greeting_for_hour(8) == "صباح الخير"


def test_boundary_11_12(mod):
    assert mod.greeting_for_hour(11) == "صباح الخير"
    assert mod.greeting_for_hour(12) == "نهار موفّق"


def test_afternoon(mod):
    assert mod.greeting_for_hour(14) == "نهار موفّق"


def test_boundary_16_17(mod):
    assert mod.greeting_for_hour(16) == "نهار موفّق"
    assert mod.greeting_for_hour(17) == "مساء الخير"


def test_evening(mod):
    assert mod.greeting_for_hour(18) == "مساء الخير"


def test_boundary_19_20(mod):
    assert mod.greeting_for_hour(19) == "مساء الخير"
    assert mod.greeting_for_hour(20) == "مساء طيب"


def test_late_night(mod):
    assert mod.greeting_for_hour(23) == "مساء طيب"


def test_result_from_greetings_only(mod):
    greetings = {"ليلة هادئة", "صباح الخير", "نهار موفّق", "مساء الخير", "مساء طيب"}
    for hour in range(0, 24):
        assert mod.greeting_for_hour(hour) in greetings


def test_reject_24(mod):
    with pytest.raises(mod.GreetingError):
        mod.greeting_for_hour(24)


def test_reject_negative(mod):
    with pytest.raises(mod.GreetingError):
        mod.greeting_for_hour(-1)


def test_message_mentions_range(mod):
    with pytest.raises(mod.GreetingError) as excinfo:
        mod.greeting_for_hour(25)
    assert "0..23" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.GreetingError):
        mod.greeting_for_hour(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.GreetingError):
        mod.greeting_for_hour("8")


def test_error_is_value_error(mod):
    assert issubclass(mod.GreetingError, ValueError)
