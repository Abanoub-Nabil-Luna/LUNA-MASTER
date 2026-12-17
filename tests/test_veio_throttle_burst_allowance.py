# -*- coding: utf-8 -*-
"""اختبارات سماح الدفعة (veio_throttle_burst_allowance) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_throttle_burst_allowance.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_throttle_burst_allowance", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_cap_binds(mod):
    result = mod.burst_allowance(10, 3)
    assert result["allowed_size"] == 3
    assert result["burst_capped"] is True


def test_balance_binds(mod):
    result = mod.burst_allowance(2, 5)
    assert result["allowed_size"] == 2
    assert result["burst_capped"] is False


def test_exact_balance_equals_cap(mod):
    result = mod.burst_allowance(5, 5)
    assert result["allowed_size"] == 5
    assert result["burst_capped"] is False


def test_remaining_after_cap(mod):
    result = mod.burst_allowance(10, 3)
    assert result["remaining_after"] == 7


def test_remaining_after_balance(mod):
    result = mod.burst_allowance(2, 5)
    assert result["remaining_after"] == 0


def test_zero_balance(mod):
    result = mod.burst_allowance(0, 5)
    assert result["allowed_size"] == 0
    assert result["burst_capped"] is False
    assert result["remaining_after"] == 0


def test_result_keys(mod):
    result = mod.burst_allowance(4, 2)
    assert set(result.keys()) == {"allowed_size", "remaining_after", "burst_capped"}


def test_reject_negative_balance(mod):
    with pytest.raises(mod.BurstAllowanceError):
        mod.burst_allowance(-1, 5)


def test_reject_zero_cap(mod):
    with pytest.raises(mod.BurstAllowanceError):
        mod.burst_allowance(5, 0)


def test_reject_bool(mod):
    with pytest.raises(mod.BurstAllowanceError):
        mod.burst_allowance(True, 5)


def test_reject_non_int(mod):
    with pytest.raises(mod.BurstAllowanceError):
        mod.burst_allowance("5", 3)


def test_error_is_value_error(mod):
    assert issubclass(mod.BurstAllowanceError, ValueError)
