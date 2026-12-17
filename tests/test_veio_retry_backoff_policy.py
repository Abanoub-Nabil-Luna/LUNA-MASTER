# -*- coding: utf-8 -*-
"""اختبارات سياسة التراجع التصاعدي (veio_retry_backoff_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_retry_backoff_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_retry_backoff_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_first_attempt_is_base(mod):
    assert mod.backoff_delay(1, 500, 2, 30000) == 500


def test_second_attempt_doubles(mod):
    assert mod.backoff_delay(2, 500, 2, 30000) == 1000


def test_third_attempt_quadruples(mod):
    assert mod.backoff_delay(3, 500, 2, 30000) == 2000


def test_cap_limits_growth(mod):
    assert mod.backoff_delay(7, 500, 2, 30000) == 30000
    assert mod.backoff_delay(20, 500, 2, 30000) == 30000


def test_factor_one_stays_flat(mod):
    assert mod.backoff_delay(5, 700, 1, 30000) == 700


def test_schedule_shape(mod):
    delays = mod.schedule_delays(4, 100, 2, 10000)
    assert delays == [100, 200, 400, 800]


def test_schedule_matches_single(mod):
    delays = mod.schedule_delays(6, 500, 2, 30000)
    for attempt, delay in enumerate(delays, start=1):
        assert delay == mod.backoff_delay(attempt, 500, 2, 30000)


def test_schedule_non_decreasing(mod):
    delays = mod.schedule_delays(8, 500, 3, 5000)
    assert delays == sorted(delays)


def test_cap_attempt_calculation(mod):
    assert mod.attempts_until_cap(500, 2, 30000) == 7
    assert mod.attempts_until_cap(1000, 1, 1000) == 1


def test_reject_zero_attempt(mod):
    with pytest.raises(mod.BackoffError):
        mod.backoff_delay(0)


def test_reject_negative_attempt(mod):
    with pytest.raises(mod.BackoffError):
        mod.backoff_delay(-2)


def test_reject_bool_attempt(mod):
    with pytest.raises(mod.BackoffError):
        mod.backoff_delay(True)


def test_reject_zero_base(mod):
    with pytest.raises(mod.BackoffError):
        mod.backoff_delay(1, 0, 2, 30000)


def test_reject_zero_factor(mod):
    with pytest.raises(mod.BackoffError):
        mod.backoff_delay(1, 500, 0, 30000)


def test_reject_max_below_base(mod):
    with pytest.raises(mod.BackoffError):
        mod.backoff_delay(1, 500, 2, 100)


def test_reject_bad_attempts_count(mod):
    with pytest.raises(mod.BackoffError):
        mod.schedule_delays(0)


def test_error_is_value_error(mod):
    assert issubclass(mod.BackoffError, ValueError)

