# -*- coding: utf-8 -*-
"""اختبارات تنسيق النسب (luna_percent_format_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_percent_format_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_percent_format_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_half(mod):
    assert mod.format_percent(0.5) == "50%"


def test_third_floors_to_33(mod):
    assert mod.format_percent(0.333) == "33%"


def test_third_one_decimal(mod):
    assert mod.format_percent(0.333, 1) == "33.3%"


def test_half_up_rounding(mod):
    assert mod.format_percent(0.125) == "13%"


def test_exact_half_one_decimal(mod):
    assert mod.format_percent(0.125, 1) == "12.5%"


def test_two_decimals(mod):
    assert mod.format_percent(0.1234, 2) == "12.34%"


def test_bounds(mod):
    assert mod.format_percent(0) == "0%"
    assert mod.format_percent(1) == "100%"


def test_int_bounds_accepted(mod):
    assert mod.format_percent(0) == "0%"
    assert mod.format_percent(1) == "100%"


def test_arabic_half(mod):
    assert mod.format_percent_ar(0.5) == "٥٠٪"


def test_arabic_rounding(mod):
    assert mod.format_percent_ar(0.125) == "١٣٪"


def test_arabic_decimals(mod):
    assert mod.format_percent_ar(0.333, 1) == "٣٣.٣٪"


def test_reject_over_one(mod):
    with pytest.raises(mod.PercentError):
        mod.format_percent(1.5)


def test_reject_negative(mod):
    with pytest.raises(mod.PercentError):
        mod.format_percent(-0.1)


def test_reject_three_decimals(mod):
    with pytest.raises(mod.PercentError):
        mod.format_percent(0.5, 3)


def test_reject_bool_fraction(mod):
    with pytest.raises(mod.PercentError):
        mod.format_percent(True)


def test_reject_bool_decimals(mod):
    with pytest.raises(mod.PercentError):
        mod.format_percent(0.5, True)


def test_error_is_value_error(mod):
    assert issubclass(mod.PercentError, ValueError)
