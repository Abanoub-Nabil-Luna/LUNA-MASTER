# -*- coding: utf-8 -*-
"""اختبارات قطاعات الحلقة (veio_progress_ring_segments) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_progress_ring_segments.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_progress_ring_segments", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_sector_count(mod):
    assert mod.SECTOR_COUNT == 8


def test_half_filled(mod):
    result = mod.ring_segments(50)
    assert result["filled"] == 4
    assert result["empty"] == 4


def test_zero_percent(mod):
    result = mod.ring_segments(0)
    assert result["filled"] == 0
    assert result["empty"] == 8


def test_tiny_positive_gets_one(mod):
    result = mod.ring_segments(5)
    assert result["filled"] == 1


def test_full(mod):
    result = mod.ring_segments(100)
    assert result["filled"] == 8
    assert result["empty"] == 0


def test_quarter(mod):
    assert mod.ring_segments(25)["filled"] == 2


def test_floor_not_round(mod):
    assert mod.ring_segments(49)["filled"] == 3


def test_parts_sum(mod):
    result = mod.ring_segments(37)
    assert result["filled"] + result["empty"] == result["total"]


def test_result_keys(mod):
    result = mod.ring_segments(50)
    assert set(result.keys()) == {"filled", "empty", "total"}


def test_reject_negative(mod):
    with pytest.raises(mod.RingSegmentsError):
        mod.ring_segments(-1)


def test_reject_over_hundred(mod):
    with pytest.raises(mod.RingSegmentsError):
        mod.ring_segments(101)


def test_message_mentions_range(mod):
    with pytest.raises(mod.RingSegmentsError) as excinfo:
        mod.ring_segments(150)
    assert "100" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.RingSegmentsError):
        mod.ring_segments(True)


def test_reject_non_number(mod):
    with pytest.raises(mod.RingSegmentsError):
        mod.ring_segments("50")


def test_error_is_value_error(mod):
    assert issubclass(mod.RingSegmentsError, ValueError)
