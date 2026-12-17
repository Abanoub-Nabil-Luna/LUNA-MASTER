# -*- coding: utf-8 -*-
"""اختبارات جدول الشهور (luna_month_names_ar_table) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_month_names_ar_table.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_month_names_ar_table", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_twelve_names(mod):
    assert len(mod.MONTH_NAMES_AR) == 12


def test_first_and_last(mod):
    assert mod.month_name(1) == "يناير"
    assert mod.month_name(12) == "ديسمبر"


def test_name_index_roundtrip(mod):
    for index in range(1, 13):
        assert mod.month_index(mod.month_name(index)) == index


def test_march_index(mod):
    assert mod.month_index("مارس") == 3


def test_index_trims_whitespace(mod):
    assert mod.month_index("  مايو  ") == 5


def test_leap_rule_2024(mod):
    assert mod.is_leap_year(2024) is True
    assert mod.days_in_month(2, 2024) == 29


def test_non_leap_2023(mod):
    assert mod.is_leap_year(2023) is False
    assert mod.days_in_month(2, 2023) == 28


def test_century_non_leap_1900(mod):
    assert mod.is_leap_year(1900) is False
    assert mod.days_in_month(2, 1900) == 28


def test_quarter_century_leap_2000(mod):
    assert mod.is_leap_year(2000) is True
    assert mod.days_in_month(2, 2000) == 29


def test_thirty_day_months(mod):
    assert mod.days_in_month(4, 2023) == 30
    assert mod.days_in_month(6, 2023) == 30
    assert mod.days_in_month(11, 2023) == 30


def test_thirty_one_day_months(mod):
    assert mod.days_in_month(7, 2023) == 31
    assert mod.days_in_month(12, 2023) == 31


def test_days_independent_of_year_for_non_feb(mod):
    assert mod.days_in_month(1, 2020) == mod.days_in_month(1, 2021)


def test_reject_month_zero(mod):
    with pytest.raises(mod.MonthTableError):
        mod.month_name(0)


def test_reject_month_13(mod):
    with pytest.raises(mod.MonthTableError):
        mod.month_name(13)


def test_reject_unknown_name(mod):
    with pytest.raises(mod.MonthTableError):
        mod.month_index("شهر")


def test_reject_bool_month(mod):
    with pytest.raises(mod.MonthTableError):
        mod.month_name(True)


def test_reject_bad_year(mod):
    with pytest.raises(mod.MonthTableError):
        mod.days_in_month(2, 0)
    with pytest.raises(mod.MonthTableError):
        mod.days_in_month(2, True)


def test_error_is_value_error(mod):
    assert issubclass(mod.MonthTableError, ValueError)
