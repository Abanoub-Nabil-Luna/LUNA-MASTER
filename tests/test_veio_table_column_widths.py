# -*- coding: utf-8 -*-
"""اختبارات أعمدة الجدول (veio_table_column_widths) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_table_column_widths.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_table_column_widths", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_even_split(mod):
    assert mod.column_widths(100, 4) == [25, 25, 25, 25]


def test_remainder_to_first_columns(mod):
    assert mod.column_widths(100, 3) == [34, 33, 33]


def test_remainder_two_columns(mod):
    assert mod.column_widths(101, 3) == [34, 34, 33]


def test_single_column(mod):
    assert mod.column_widths(50, 1) == [50]


def test_exact_division(mod):
    assert mod.column_widths(90, 3) == [30, 30, 30]


def test_min_width_respected(mod):
    widths = mod.column_widths(10, 3, 3)
    assert min(widths) >= 3


def test_min_width_recalculated(mod):
    assert mod.column_widths(12, 2, 5) == [6, 6]


def test_sum_equals_total(mod):
    for total in (0, 7, 50, 100):
        for columns in (1, 2, 5):
            widths = mod.column_widths(total, columns)
            assert sum(widths) == total


def test_zero_total_one_column(mod):
    assert mod.column_widths(0, 1) == [0]


def test_sum_widths_basic(mod):
    assert mod.sum_widths([34, 33, 33]) == 100


def test_sum_widths_empty_rejected(mod):
    with pytest.raises(mod.ColumnWidthsError):
        mod.sum_widths([])


def test_reject_zero_columns(mod):
    with pytest.raises(mod.ColumnWidthsError):
        mod.column_widths(100, 0)


def test_reject_negative_total(mod):
    with pytest.raises(mod.ColumnWidthsError):
        mod.column_widths(-5, 2)


def test_reject_infeasible_min_width(mod):
    with pytest.raises(mod.ColumnWidthsError):
        mod.column_widths(5, 3, 2)


def test_reject_bool_columns(mod):
    with pytest.raises(mod.ColumnWidthsError):
        mod.column_widths(100, True)


def test_reject_non_int(mod):
    with pytest.raises(mod.ColumnWidthsError):
        mod.column_widths("100", 2)


def test_message_mentions_columns(mod):
    with pytest.raises(mod.ColumnWidthsError) as excinfo:
        mod.column_widths(4, 3, 2)
    assert "3" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.ColumnWidthsError, ValueError)
