# -*- coding: utf-8 -*-
"""اختبارات السنة الكبيسة (luna_leap_year_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_leap_year_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_leap_year_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_year_2000_leap(mod):
    assert mod.is_leap_year(2000) is True


def test_year_1900_not_leap(mod):
    assert mod.is_leap_year(1900) is False


def test_year_2024_leap(mod):
    assert mod.is_leap_year(2024) is True


def test_year_2023_not_leap(mod):
    assert mod.is_leap_year(2023) is False


def test_year_2004_leap(mod):
    assert mod.is_leap_year(2004) is True


def test_year_2100_not_leap(mod):
    assert mod.is_leap_year(2100) is False


def test_month_days_table_size(mod):
    assert len(mod.MONTH_DAYS) == 12
    assert sum(mod.MONTH_DAYS.values()) == 364


def test_feb_leap_29(mod):
    assert mod.days_in_month(2024, 2) == 29


def test_feb_common_28(mod):
    assert mod.days_in_month(2023, 2) == 28


def test_april_30(mod):
    assert mod.days_in_month(2024, 4) == 30


def test_december_31(mod):
    assert mod.days_in_month(2024, 12) == 31


def test_reject_year_zero(mod):
    with pytest.raises(mod.LeapYearError):
        mod.is_leap_year(0)


def test_reject_year_over_range(mod):
    with pytest.raises(mod.LeapYearError):
        mod.is_leap_year(10000)


def test_reject_bool_year(mod):
    with pytest.raises(mod.LeapYearError):
        mod.is_leap_year(True)


def test_reject_month_zero(mod):
    with pytest.raises(mod.LeapYearError):
        mod.days_in_month(2024, 0)


def test_reject_month_thirteen(mod):
    with pytest.raises(mod.LeapYearError):
        mod.days_in_month(2024, 13)


def test_message_mentions_range(mod):
    with pytest.raises(mod.LeapYearError) as excinfo:
        mod.is_leap_year(0)
    assert "1..9999" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.LeapYearError, ValueError)
