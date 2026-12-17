# -*- coding: utf-8 -*-
"""اختبارات وسم الشبكة (veio_grid_position_label) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_grid_position_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_grid_position_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_first_cell(mod):
    assert mod.grid_position_label(1, 1, 3, 4) == "صف 1، عمود 1"


def test_middle_cell(mod):
    assert mod.grid_position_label(2, 3, 3, 4) == "صف 2، عمود 3"


def test_last_cell(mod):
    assert mod.grid_position_label(3, 4, 3, 4) == "صف 3، عمود 4"


def test_one_by_one_grid(mod):
    assert mod.grid_position_label(1, 1, 1, 1) == "صف 1، عمود 1"


def test_wide_grid(mod):
    assert mod.grid_position_label(1, 12, 2, 12) == "صف 1، عمود 12"


def test_row_out_of_bounds(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label(4, 1, 3, 4)


def test_col_out_of_bounds(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label(1, 5, 3, 4)


def test_row_message_mentions_limit(mod):
    with pytest.raises(mod.GridLabelError) as excinfo:
        mod.grid_position_label(9, 1, 3, 4)
    assert "3" in str(excinfo.value)


def test_reject_zero_row(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label(0, 1, 3, 4)


def test_reject_zero_rows(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label(1, 1, 0, 4)


def test_reject_negative_cols(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label(1, 1, 3, -2)


def test_reject_bool(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label(True, 1, 3, 4)


def test_reject_non_int(mod):
    with pytest.raises(mod.GridLabelError):
        mod.grid_position_label("1", 1, 3, 4)


def test_error_is_value_error(mod):
    assert issubclass(mod.GridLabelError, ValueError)
