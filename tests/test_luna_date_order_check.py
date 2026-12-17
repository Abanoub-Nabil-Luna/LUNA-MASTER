# -*- coding: utf-8 -*-
"""اختبارات فحص ترتيب تاريخين — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_date_order_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_date_order_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_earlier_year_true(mod):
    assert mod.date_not_later(2024, 1, 1, 2024, 12, 31) is True


def test_same_date_true(mod):
    assert mod.date_not_later(2024, 6, 15, 2024, 6, 15) is True


def test_later_date_false(mod):
    assert mod.date_not_later(2025, 1, 1, 2024, 12, 31) is False


def test_same_year_month_compares_day(mod):
    assert mod.date_not_later(2024, 6, 14, 2024, 6, 15) is True
    assert mod.date_not_later(2024, 6, 16, 2024, 6, 15) is False


def test_same_year_compares_month(mod):
    assert mod.date_not_later(2024, 5, 20, 2024, 6, 1) is True
    assert mod.date_not_later(2024, 7, 1, 2024, 6, 30) is False


def test_year_boundaries(mod):
    assert mod.date_not_later(1999, 12, 31, 2000, 1, 1) is True


def test_first_day_of_month(mod):
    assert mod.date_not_later(2024, 1, 1, 2024, 1, 1) is True


def test_result_is_bool(mod):
    assert isinstance(mod.date_not_later(2024, 1, 1, 2024, 1, 2), bool)


def test_reject_month_thirteen(mod):
    with pytest.raises(mod.DateOrderError):
        mod.date_not_later(2024, 13, 1, 2024, 12, 31)


def test_reject_day_zero(mod):
    with pytest.raises(mod.DateOrderError):
        mod.date_not_later(2024, 1, 0, 2024, 12, 31)


def test_reject_day_thirty_two(mod):
    with pytest.raises(mod.DateOrderError):
        mod.date_not_later(2024, 1, 32, 2024, 12, 31)


def test_reject_bool(mod):
    with pytest.raises(mod.DateOrderError):
        mod.date_not_later(True, 1, 1, 2024, 1, 1)


def test_reject_float(mod):
    with pytest.raises(mod.DateOrderError):
        mod.date_not_later(2024.0, 1, 1, 2024, 1, 1)


def test_error_is_value_error(mod):
    assert issubclass(mod.DateOrderError, ValueError)
