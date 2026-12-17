# -*- coding: utf-8 -*-
"""اختبارات رصيد الإعادة (veio_retry_budget_remaining) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_retry_budget_remaining.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_retry_budget_remaining", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_partial_consumption(mod):
    result = mod.retry_budget_remaining(5, 2)
    assert result["remaining"] == 3
    assert result["exhausted"] is False


def test_exact_consumption(mod):
    result = mod.retry_budget_remaining(3, 3)
    assert result["remaining"] == 0
    assert result["exhausted"] is True


def test_over_consumption_clamped(mod):
    result = mod.retry_budget_remaining(3, 5)
    assert result["remaining"] == 0
    assert result["exhausted"] is True


def test_zero_consumed(mod):
    result = mod.retry_budget_remaining(4, 0)
    assert result["remaining"] == 4
    assert result["exhausted"] is False


def test_one_budget_one_consumed(mod):
    result = mod.retry_budget_remaining(1, 1)
    assert result["exhausted"] is True


def test_result_keys(mod):
    result = mod.retry_budget_remaining(5, 1)
    assert set(result.keys()) == {"remaining", "exhausted"}


def test_reject_zero_budget(mod):
    with pytest.raises(mod.RetryBudgetError):
        mod.retry_budget_remaining(0, 0)


def test_reject_negative_budget(mod):
    with pytest.raises(mod.RetryBudgetError):
        mod.retry_budget_remaining(-3, 0)


def test_reject_negative_consumed(mod):
    with pytest.raises(mod.RetryBudgetError):
        mod.retry_budget_remaining(3, -1)


def test_message_mentions_positive(mod):
    with pytest.raises(mod.RetryBudgetError) as excinfo:
        mod.retry_budget_remaining(0, 1)
    assert "موجبة" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.RetryBudgetError):
        mod.retry_budget_remaining(True, 0)


def test_reject_non_int(mod):
    with pytest.raises(mod.RetryBudgetError):
        mod.retry_budget_remaining("5", 0)


def test_error_is_value_error(mod):
    assert issubclass(mod.RetryBudgetError, ValueError)
