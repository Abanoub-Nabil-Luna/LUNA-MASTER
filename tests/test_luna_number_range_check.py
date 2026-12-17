# -*- coding: utf-8 -*-
"""اختبارات فحص مدى العدد — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_number_range_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_number_range_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_inside_true(mod):
    assert mod.in_range(5, 1, 10) is True


def test_below_false(mod):
    assert mod.in_range(0, 1, 10) is False


def test_above_false(mod):
    assert mod.in_range(11, 1, 10) is False


def test_lower_bound_true(mod):
    assert mod.in_range(1, 1, 10) is True


def test_upper_bound_true(mod):
    assert mod.in_range(10, 1, 10) is True


def test_negative_range(mod):
    assert mod.in_range(-5, -10, -1) is True
    assert mod.in_range(0, -10, -1) is False


def test_single_point_range(mod):
    assert mod.in_range(7, 7, 7) is True
    assert mod.in_range(8, 7, 7) is False


def test_result_is_bool(mod):
    assert isinstance(mod.in_range(3, 1, 5), bool)


def test_reject_inverted_range(mod):
    with pytest.raises(mod.RangeCheckError):
        mod.in_range(5, 10, 1)


def test_reject_bool_value(mod):
    with pytest.raises(mod.RangeCheckError):
        mod.in_range(True, 1, 10)


def test_reject_float_bound(mod):
    with pytest.raises(mod.RangeCheckError):
        mod.in_range(5, 1.0, 10)


def test_reject_str_value(mod):
    with pytest.raises(mod.RangeCheckError):
        mod.in_range("5", 1, 10)


def test_error_is_value_error(mod):
    assert issubclass(mod.RangeCheckError, ValueError)
