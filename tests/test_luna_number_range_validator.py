# -*- coding: utf-8 -*-
"""اختبارات مدقق النطاق (luna_number_range_validator) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_number_range_validator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_number_range_validator", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_within_middle(mod):
    verdict = mod.range_verdict(5, 1, 10)
    assert verdict["within"] is True
    assert verdict["distance_to_bounds"] == (4, 5)


def test_boundaries_inclusive(mod):
    assert mod.range_verdict(1, 1, 10)["within"] is True
    assert mod.range_verdict(10, 1, 10)["within"] is True


def test_below_range(mod):
    verdict = mod.range_verdict(0, 1, 10)
    assert verdict["within"] is False
    assert verdict["distance_to_bounds"] == (-1, 10)


def test_above_range(mod):
    verdict = mod.range_verdict(11, 1, 10)
    assert verdict["within"] is False


def test_single_point_range(mod):
    verdict = mod.range_verdict(3, 3, 3)
    assert verdict["within"] is True
    assert verdict["distance_to_bounds"] == (0, 0)


def test_float_values(mod):
    verdict = mod.range_verdict(0.5, 0.0, 1.0)
    assert verdict["within"] is True


def test_negative_range(mod):
    assert mod.range_verdict(-5, -10, -1)["within"] is True


def test_verdict_keys(mod):
    verdict = mod.range_verdict(5, 1, 10)
    assert set(verdict.keys()) == {"value", "within", "distance_to_bounds"}


def test_value_preserved_untouched(mod):
    verdict = mod.range_verdict(50, 1, 10)
    assert verdict["value"] == 50


def test_reject_inverted_range(mod):
    with pytest.raises(mod.RangeValidatorError):
        mod.range_verdict(5, 10, 1)


def test_message_mentions_bounds(mod):
    with pytest.raises(mod.RangeValidatorError) as excinfo:
        mod.range_verdict(5, 10, 1)
    assert "10" in str(excinfo.value)


def test_reject_bool_value(mod):
    with pytest.raises(mod.RangeValidatorError):
        mod.range_verdict(True, 1, 10)


def test_reject_non_number(mod):
    with pytest.raises(mod.RangeValidatorError):
        mod.range_verdict("5", 1, 10)


def test_error_is_value_error(mod):
    assert issubclass(mod.RangeValidatorError, ValueError)
