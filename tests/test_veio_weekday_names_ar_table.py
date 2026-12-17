# -*- coding: utf-8 -*-
"""اختبارات جدول الأسبوع (veio_weekday_names_ar_table) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_weekday_names_ar_table.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_weekday_names_ar_table", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_seven_names(mod):
    assert len(mod.WEEKDAYS_AR) == 7


def test_iso_order(mod):
    assert mod.weekday_name(0) == "الاثنين"
    assert mod.weekday_name(6) == "الأحد"


def test_name_index_roundtrip(mod):
    for index in range(7):
        assert mod.weekday_index(mod.weekday_name(index)) == index


def test_index_trims_whitespace(mod):
    assert mod.weekday_index("  الخميس  ") == 3


def test_weekend_friday_saturday(mod):
    assert mod.is_weekend(4) is True
    assert mod.is_weekend(5) is True


def test_workdays(mod):
    assert mod.is_weekend(0) is False
    assert mod.is_weekend(3) is False
    assert mod.is_weekend(6) is False


def test_weekend_indices_constant(mod):
    assert mod.WEEKEND_INDICES == frozenset([4, 5])


def test_reject_index_7(mod):
    with pytest.raises(mod.WeekdayError):
        mod.weekday_name(7)


def test_reject_negative(mod):
    with pytest.raises(mod.WeekdayError):
        mod.is_weekend(-1)


def test_reject_unknown_name(mod):
    with pytest.raises(mod.WeekdayError):
        mod.weekday_index("يوم")


def test_reject_bool(mod):
    with pytest.raises(mod.WeekdayError):
        mod.weekday_name(True)


def test_reject_non_string(mod):
    with pytest.raises(mod.WeekdayError):
        mod.weekday_index(3)


def test_error_is_value_error(mod):
    assert issubclass(mod.WeekdayError, ValueError)
