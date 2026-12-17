# -*- coding: utf-8 -*-
"""اختبارات تقسيم مدى التواريخ — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_date_range_splitter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_date_range_splitter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_exact_multiple_slices(mod):
    slices = mod.split_range("2026-01-01", "2026-01-31", slice_days=10)
    assert [s.days for s in slices] == [10, 10, 10]
    assert [s.index for s in slices] == [0, 1, 2]
    assert slices[0].start == "2026-01-01" and slices[-1].end == "2026-01-31"


def test_remainder_last_slice_shorter(mod):
    slices = mod.split_range("2026-01-01", "2026-01-25", slice_days=10)
    assert [s.days for s in slices] == [10, 10, 5]


def test_span_smaller_than_slice(mod):
    slices = mod.split_range("2026-01-01", "2026-01-05", slice_days=30)
    assert len(slices) == 1 and slices[0].days == 4


def test_rejections(mod):
    with pytest.raises(mod.RangeError):
        mod.split_range("2026-02-01", "2026-01-01")
    with pytest.raises(mod.RangeError):
        mod.split_range("2026-01-01", "2026-01-01")
    with pytest.raises(mod.RangeError):
        mod.split_range("تالف", "2026-01-02")
    with pytest.raises(mod.RangeError):
        mod.split_range("2026-01-01", "ليس تاريخًا")
    with pytest.raises(mod.RangeError):
        mod.split_range("2020-01-01", "2031-01-02")  # > 10 سنوات
    for bad in (0, 366, "شهر", True, 2.5):
        with pytest.raises(mod.RangeError):
            mod.split_range("2026-01-01", "2026-03-01", slice_days=bad)


def test_max_span_boundary_allowed(mod):
    slices = mod.split_range("2020-01-01", "2030-01-01", slice_days=365)
    assert sum(s.days for s in slices) == 3650


def test_overlap_days(mod):
    assert mod.overlap_days("2026-01-01", "2026-01-10", "2026-01-05", "2026-01-20") == 5
    assert mod.overlap_days("2026-01-01", "2026-01-10", "2026-01-10", "2026-01-20") == 0
    assert mod.overlap_days("2026-01-01", "2026-01-10", "2025-12-01", "2026-01-02") == 1
    with pytest.raises(mod.RangeError):
        mod.overlap_days("2026-01-10", "2026-01-01", "2026-01-01", "2026-02-01")


def test_contiguous_slices_cover_span(mod):
    start, end, step = "2026-01-01", "2026-02-15", 7
    slices = mod.split_range(start, end, slice_days=step)
    assert slices[0].start == start and slices[-1].end == end
    for first, second in zip(slices, slices[1:]):
        assert first.end == second.start


def test_dict_shape(mod):
    payload = mod.split_range("2026-01-01", "2026-01-03")[0].to_dict()
    assert set(payload) == {"index", "start", "end", "days"}
