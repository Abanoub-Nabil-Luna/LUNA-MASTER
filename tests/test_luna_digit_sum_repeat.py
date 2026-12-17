# -*- coding: utf-8 -*-
"""اختبارات مجموع الأرقام (luna_digit_sum_repeat) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_digit_sum_repeat.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_digit_sum_repeat", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_digit_sum_2026(mod):
    assert mod.digit_sum(2026) == 10


def test_digit_sum_single(mod):
    assert mod.digit_sum(7) == 7


def test_digit_sum_zero(mod):
    assert mod.digit_sum(0) == 0


def test_digit_sum_nines(mod):
    assert mod.digit_sum(999) == 27


def test_root_single_digit_zero_steps(mod):
    result = mod.digital_root(5)
    assert result == {"root": 5, "steps": 0}


def test_root_zero(mod):
    result = mod.digital_root(0)
    assert result == {"root": 0, "steps": 0}


def test_root_9875(mod):
    result = mod.digital_root(9875)
    assert result["root"] == 2
    assert result["steps"] == 3


def test_root_2026(mod):
    result = mod.digital_root(2026)
    assert result["root"] == 1
    assert result["steps"] == 2


def test_root_ten(mod):
    result = mod.digital_root(10)
    assert result == {"root": 1, "steps": 1}


def test_result_keys(mod):
    result = mod.digital_root(25)
    assert set(result.keys()) == {"root", "steps"}


def test_root_always_single_digit(mod):
    for value in (0, 9, 10, 99, 100, 9999, 123456):
        assert 0 <= mod.digital_root(value)["root"] <= 9


def test_reject_negative_sum(mod):
    with pytest.raises(mod.DigitSumError):
        mod.digit_sum(-1)


def test_reject_negative_root(mod):
    with pytest.raises(mod.DigitSumError):
        mod.digital_root(-5)


def test_reject_bool(mod):
    with pytest.raises(mod.DigitSumError):
        mod.digit_sum(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.DigitSumError):
        mod.digital_root("25")


def test_error_is_value_error(mod):
    assert issubclass(mod.DigitSumError, ValueError)
