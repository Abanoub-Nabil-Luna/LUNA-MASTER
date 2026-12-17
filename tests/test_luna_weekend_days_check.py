# -*- coding: utf-8 -*-
"""اختبارات فحص نهاية الأسبوع — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_weekend_days_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_weekend_days_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_seven_days(mod):
    assert len(mod.WEEK_DAYS) == 7


def test_two_weekend_days(mod):
    assert mod.WEEKEND_DAYS == ("الجمعة", "السبت")


def test_friday_true(mod):
    assert mod.is_weekend("الجمعة") is True


def test_saturday_true(mod):
    assert mod.is_weekend("السبت") is True


def test_sunday_false(mod):
    assert mod.is_weekend("الأحد") is False


def test_monday_false(mod):
    assert mod.is_weekend("الإثنين") is False


def test_all_days_bool(mod):
    for day in mod.WEEK_DAYS:
        assert isinstance(mod.is_weekend(day), bool)


def test_weekend_subset_of_week(mod):
    assert set(mod.WEEKEND_DAYS) <= set(mod.WEEK_DAYS)


def test_reject_unknown_day(mod):
    with pytest.raises(mod.WeekendCheckError):
        mod.is_weekend("يوم المعركة")


def test_unknown_message_has_name(mod):
    with pytest.raises(mod.WeekendCheckError) as excinfo:
        mod.is_weekend("عيد")
    assert "عيد" in str(excinfo.value)


def test_reject_empty(mod):
    with pytest.raises(mod.WeekendCheckError):
        mod.is_weekend("")


def test_reject_non_str(mod):
    with pytest.raises(mod.WeekendCheckError):
        mod.is_weekend(5)


def test_reject_bool(mod):
    with pytest.raises(mod.WeekendCheckError):
        mod.is_weekend(True)


def test_error_is_value_error(mod):
    assert issubclass(mod.WeekendCheckError, ValueError)
