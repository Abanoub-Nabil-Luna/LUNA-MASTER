# -*- coding: utf-8 -*-
"""اختبارات وسم الفترة اليومية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_am_pm_label_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_am_pm_label_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_five_periods(mod):
    assert mod.DAY_PERIODS == ("صباحًا", "ظهرًا", "عصرًا", "مساءً", "ليلًا")


def test_morning_zero(mod):
    assert mod.day_period_label(0) == "صباحًا"


def test_morning_eleven(mod):
    assert mod.day_period_label(11) == "صباحًا"


def test_noon_twelve(mod):
    assert mod.day_period_label(12) == "ظهرًا"


def test_noon_fifteen(mod):
    assert mod.day_period_label(15) == "ظهرًا"


def test_afternoon_sixteen(mod):
    assert mod.day_period_label(16) == "عصرًا"


def test_afternoon_eighteen(mod):
    assert mod.day_period_label(18) == "عصرًا"


def test_evening_nineteen(mod):
    assert mod.day_period_label(19) == "مساءً"


def test_night_twenty_three(mod):
    assert mod.day_period_label(23) == "ليلًا"


def test_result_from_names_only(mod):
    for h in range(24):
        assert mod.day_period_label(h) in mod.DAY_PERIODS


def test_reject_negative(mod):
    with pytest.raises(mod.DayPeriodError):
        mod.day_period_label(-1)


def test_reject_twenty_four(mod):
    with pytest.raises(mod.DayPeriodError):
        mod.day_period_label(24)


def test_reject_bool(mod):
    with pytest.raises(mod.DayPeriodError):
        mod.day_period_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.DayPeriodError):
        mod.day_period_label(9.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.DayPeriodError, ValueError)
