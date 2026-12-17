# -*- coding: utf-8 -*-
"""اختبارات عدّاد الخنق (veio_throttle_window_counter) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_throttle_window_counter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_throttle_window_counter", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_allowed_with_remaining(mod):
    verdict = mod.window_verdict(3, 5)
    assert verdict["allowed"] is True
    assert verdict["remaining"] == 2
    assert verdict["used"] == 3


def test_limit_reached(mod):
    verdict = mod.window_verdict(5, 5)
    assert verdict["allowed"] is False
    assert verdict["remaining"] == 0


def test_over_limit_clamped(mod):
    verdict = mod.window_verdict(7, 5)
    assert verdict["allowed"] is False
    assert verdict["remaining"] == 0


def test_zero_used(mod):
    verdict = mod.window_verdict(0, 1)
    assert verdict["allowed"] is True
    assert verdict["remaining"] == 1


def test_verdict_keys(mod):
    verdict = mod.window_verdict(1, 2)
    assert set(verdict.keys()) == {"used", "allowed", "remaining"}


def test_bucket_zero_window(mod):
    assert mod.window_bucket(0, 5) == 0
    assert mod.window_bucket(4, 5) == 0


def test_bucket_one(mod):
    assert mod.window_bucket(5, 5) == 1
    assert mod.window_bucket(9, 5) == 1


def test_bucket_two(mod):
    assert mod.window_bucket(11, 5) == 2


def test_bucket_size_one(mod):
    assert mod.window_bucket(7, 1) == 7


def test_reject_negative_used(mod):
    with pytest.raises(mod.ThrottleError):
        mod.window_verdict(-1, 5)


def test_reject_zero_limit(mod):
    with pytest.raises(mod.ThrottleError):
        mod.window_verdict(0, 0)


def test_reject_negative_index(mod):
    with pytest.raises(mod.ThrottleError):
        mod.window_bucket(-1, 5)


def test_reject_zero_window_size(mod):
    with pytest.raises(mod.ThrottleError):
        mod.window_bucket(0, 0)


def test_reject_bool(mod):
    with pytest.raises(mod.ThrottleError):
        mod.window_verdict(True, 5)
    with pytest.raises(mod.ThrottleError):
        mod.window_bucket(True, 5)


def test_reject_non_int(mod):
    with pytest.raises(mod.ThrottleError):
        mod.window_verdict("3", 5)


def test_error_is_value_error(mod):
    assert issubclass(mod.ThrottleError, ValueError)
