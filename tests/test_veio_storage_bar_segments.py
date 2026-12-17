# -*- coding: utf-8 -*-
"""اختبارات مقاطع شريط التخزين — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_storage_bar_segments.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_storage_bar_segments", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_total_is_ten(mod):
    assert mod.TOTAL_SEGMENTS == 10


def test_zero_empty(mod):
    assert mod.storage_bar_segments(0) == 0


def test_half_five(mod):
    assert mod.storage_bar_segments(0.5) == 5


def test_point_forty_five_floors(mod):
    assert mod.storage_bar_segments(0.45) == 4


def test_point_ninety_nine_nine(mod):
    assert mod.storage_bar_segments(0.99) == 9


def test_full_ten(mod):
    assert mod.storage_bar_segments(1.0) == 10


def test_int_one_accepted(mod):
    assert mod.storage_bar_segments(1) == 10


def test_result_in_range(mod):
    for r in (0, 0.1, 0.25, 0.5, 0.75, 0.9, 1):
        assert 0 <= mod.storage_bar_segments(r) <= 10


def test_reject_negative(mod):
    with pytest.raises(mod.StorageSegmentsError):
        mod.storage_bar_segments(-0.1)


def test_reject_above_one(mod):
    with pytest.raises(mod.StorageSegmentsError):
        mod.storage_bar_segments(1.1)


def test_reject_bool(mod):
    with pytest.raises(mod.StorageSegmentsError):
        mod.storage_bar_segments(True)


def test_reject_str(mod):
    with pytest.raises(mod.StorageSegmentsError):
        mod.storage_bar_segments("0.5")


def test_error_is_value_error(mod):
    assert issubclass(mod.StorageSegmentsError, ValueError)
