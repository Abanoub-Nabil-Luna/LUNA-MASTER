# -*- coding: utf-8 -*-
"""اختبارات زوجية العدد — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_even_odd_parity.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_even_odd_parity", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_two_labels(mod):
    assert mod.PARITY_LABELS == ("زوجي", "فردي")


def test_zero_even(mod):
    assert mod.parity_label(0) == "زوجي"


def test_one_odd(mod):
    assert mod.parity_label(1) == "فردي"


def test_hundred_even(mod):
    assert mod.parity_label(100) == "زوجي"


def test_nine_nine_odd(mod):
    assert mod.parity_label(99) == "فردي"


def test_large_even(mod):
    assert mod.parity_label(123456) == "زوجي"


def test_result_from_labels_only(mod):
    for n in range(50):
        assert mod.parity_label(n) in mod.PARITY_LABELS


def test_alternation(mod):
    assert mod.parity_label(10) != mod.parity_label(11)


def test_reject_negative(mod):
    with pytest.raises(mod.ParityError):
        mod.parity_label(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.ParityError):
        mod.parity_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.ParityError):
        mod.parity_label(4.0)


def test_reject_str(mod):
    with pytest.raises(mod.ParityError):
        mod.parity_label("4")


def test_error_is_value_error(mod):
    assert issubclass(mod.ParityError, ValueError)
