# -*- coding: utf-8 -*-
"""اختبارات تقريب الدقائق — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_minutes_round_to_5.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_minutes_round_to_5", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_zero_stays_zero(mod):
    assert mod.round_to_5(0) == 0


def test_one_down(mod):
    assert mod.round_to_5(1) == 0


def test_two_down(mod):
    assert mod.round_to_5(2) == 0


def test_three_up(mod):
    assert mod.round_to_5(3) == 5


def test_five_exact(mod):
    assert mod.round_to_5(5) == 5


def test_seven_down(mod):
    assert mod.round_to_5(7) == 5


def test_eight_up(mod):
    assert mod.round_to_5(8) == 10


def test_fifty_seven_down(mod):
    assert mod.round_to_5(57) == 55


def test_fifty_eight_wraps(mod):
    assert mod.round_to_5(58) == 0


def test_result_multiple_of_five(mod):
    for m in range(60):
        assert mod.round_to_5(m) % 5 == 0


def test_result_in_valid_set(mod):
    for m in range(60):
        assert mod.round_to_5(m) in (0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55)


def test_reject_negative(mod):
    with pytest.raises(mod.MinutesRoundError):
        mod.round_to_5(-1)


def test_reject_sixty(mod):
    with pytest.raises(mod.MinutesRoundError):
        mod.round_to_5(60)


def test_reject_bool(mod):
    with pytest.raises(mod.MinutesRoundError):
        mod.round_to_5(True)


def test_reject_float(mod):
    with pytest.raises(mod.MinutesRoundError):
        mod.round_to_5(7.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.MinutesRoundError, ValueError)
