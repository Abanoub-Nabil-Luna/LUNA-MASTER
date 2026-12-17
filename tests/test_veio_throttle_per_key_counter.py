# -*- coding: utf-8 -*-
"""اختبارات العدّاد الخانق لكل مفتاح — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_throttle_per_key_counter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_throttle_per_key_counter", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def counter(mod):
    return mod.PerKeyThrottleCounter(limit=3, window_ms=1000)


def test_allows_within_limit(counter):
    assert counter.hit("a", 100) is True
    assert counter.hit("a", 200) is True
    assert counter.hit("a", 300) is True


def test_blocks_after_limit(counter):
    for i in range(3):
        counter.hit("a", 100 + i)
    assert counter.hit("a", 400) is False


def test_keys_independent(counter):
    for i in range(3):
        counter.hit("a", 100 + i)
    assert counter.hit("b", 400) is True


def test_window_expiry_allows_again(counter):
    for i in range(3):
        counter.hit("a", 100 + i)
    assert counter.hit("a", 2000) is True


def test_remaining_counts_down(counter):
    assert counter.remaining("a", 100) == 3
    counter.hit("a", 100)
    assert counter.remaining("a", 100) == 2


def test_remaining_never_negative(counter):
    for i in range(5):
        counter.hit("a", 100 + i)
    assert counter.remaining("a", 600) == 0


def test_reject_empty_key(counter):
    with pytest.raises(mod.ThrottleCounterError):
        counter.hit("", 100)


def test_reject_non_str_key(counter):
    with pytest.raises(mod.ThrottleCounterError):
        counter.hit(7, 100)


def test_reject_negative_ts(counter):
    with pytest.raises(mod.ThrottleCounterError):
        counter.hit("a", -1)


def test_reject_bool_ts(counter):
    with pytest.raises(mod.ThrottleCounterError):
        counter.hit("a", True)


def test_constructor_reject_zero_limit(mod):
    with pytest.raises(mod.ThrottleCounterError):
        mod.PerKeyThrottleCounter(limit=0)


def test_constructor_reject_negative_window(mod):
    with pytest.raises(mod.ThrottleCounterError):
        mod.PerKeyThrottleCounter(limit=3, window_ms=-5)


def test_error_is_value_error(mod):
    assert issubclass(mod.ThrottleCounterError, ValueError)
