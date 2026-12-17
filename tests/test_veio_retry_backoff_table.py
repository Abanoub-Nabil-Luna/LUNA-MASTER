# -*- coding: utf-8 -*-
"""اختبارات جدول التراجع (veio_retry_backoff_table) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_retry_backoff_table.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_retry_backoff_table", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_first_attempt_base(mod):
    assert mod.delay_for(0, 100, 1000) == 100


def test_second_attempt_doubles(mod):
    assert mod.delay_for(1, 100, 1000) == 200


def test_third_attempt(mod):
    assert mod.delay_for(2, 100, 1000) == 400


def test_fourth_attempt(mod):
    assert mod.delay_for(3, 100, 1000) == 800


def test_cap_applied(mod):
    assert mod.delay_for(10, 100, 1000) == 1000


def test_cap_exact_boundary(mod):
    assert mod.delay_for(3, 500, 4000) == 4000


def test_base_50(mod):
    assert mod.delay_for(2, 50, 10_000) == 200


def test_base_one_ms(mod):
    assert mod.delay_for(0, 1, 1000) == 1


def test_table_single_entry(mod):
    assert mod.delay_table(1, 100, 1000) == [100]


def test_table_basic(mod):
    assert mod.delay_table(4, 100, 1000) == [100, 200, 400, 800]


def test_table_empty(mod):
    assert mod.delay_table(0, 100, 1000) == []


def test_table_with_cap(mod):
    assert mod.delay_table(6, 100, 400) == [100, 200, 400, 400, 400, 400]


def test_table_non_decreasing(mod):
    table = mod.delay_table(5, 200, 5000)
    for index in range(len(table) - 1):
        assert table[index] <= table[index + 1]


def test_reject_negative_attempt(mod):
    with pytest.raises(mod.BackoffError):
        mod.delay_for(-1, 100, 1000)


def test_reject_zero_base(mod):
    with pytest.raises(mod.BackoffError):
        mod.delay_for(0, 0, 1000)


def test_reject_max_below_base(mod):
    with pytest.raises(mod.BackoffError):
        mod.delay_for(0, 500, 100)


def test_reject_negative_count(mod):
    with pytest.raises(mod.BackoffError):
        mod.delay_table(-1, 100, 1000)


def test_reject_bool(mod):
    with pytest.raises(mod.BackoffError):
        mod.delay_for(True, 100, 1000)


def test_reject_non_int(mod):
    with pytest.raises(mod.BackoffError):
        mod.delay_for("1", 100, 1000)


def test_error_is_value_error(mod):
    assert issubclass(mod.BackoffError, ValueError)
