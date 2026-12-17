# -*- coding: utf-8 -*-
"""اختبارات سلسلة إعادة المحاولة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_retry_backoff_series.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_retry_backoff_series", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_cap_is_sixty(mod):
    assert mod.BACKOFF_CAP_SECONDS == 60


def test_zero_attempt(mod):
    assert mod.backoff_seconds(0) == 1


def test_first_attempt(mod):
    assert mod.backoff_seconds(1) == 2


def test_second_attempt(mod):
    assert mod.backoff_seconds(2) == 4


def test_third_attempt(mod):
    assert mod.backoff_seconds(3) == 8


def test_fifth_attempt(mod):
    assert mod.backoff_seconds(5) == 32


def test_sixth_capped(mod):
    assert mod.backoff_seconds(6) == 60


def test_huge_attempt_capped(mod):
    assert mod.backoff_seconds(100) == 60


def test_never_exceeds_cap(mod):
    for a in range(0, 20):
        assert mod.backoff_seconds(a) <= 60


def test_non_decreasing(mod):
    values = [mod.backoff_seconds(a) for a in range(8)]
    assert values == sorted(values)


def test_reject_negative(mod):
    with pytest.raises(mod.BackoffSeriesError):
        mod.backoff_seconds(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.BackoffSeriesError):
        mod.backoff_seconds(True)


def test_reject_float(mod):
    with pytest.raises(mod.BackoffSeriesError):
        mod.backoff_seconds(2.0)


def test_reject_str(mod):
    with pytest.raises(mod.BackoffSeriesError):
        mod.backoff_seconds("2")


def test_error_is_value_error(mod):
    assert issubclass(mod.BackoffSeriesError, ValueError)
