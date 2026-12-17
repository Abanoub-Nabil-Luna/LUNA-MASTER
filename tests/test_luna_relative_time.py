"""اختبارات luna_relative_time — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_relative_time import (
    age_buckets,
    closest,
    compare,
    earliest,
    is_after,
    is_before,
    is_same,
    label_for,
    latest,
    overlaps,
    sequence_gaps,
    within_window,
)


def test_compare():
    assert compare(100, 200) == -1
    assert compare(200, 100) == 1
    assert compare(100, 100) == 0


def test_compare_tolerance():
    assert compare(100, 103, tolerance=5) == 0
    assert compare(100, 110, tolerance=5) == 1


def test_predicates():
    assert is_before(50, 100) is True
    assert is_after(150, 100) is True
    assert is_same(100, 100) is True
    assert is_same(100, 102, tolerance=2) is True


def test_label_for():
    assert label_for(50, 100) == "ماضٍ"
    assert label_for(150, 100) == "قادم"
    assert label_for(100, 100) == "حالي"


def test_closest():
    events = [10, 50, 90]
    assert closest(events, 85) == 90
    assert closest(events, 30) == 10 or closest(events, 30) == 50


def test_closest_empty():
    try:
        closest([], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_earliest_latest():
    events = [300, 100, 200]
    assert earliest(events) == 100
    assert latest(events) == 300


def test_earliest_empty():
    try:
        earliest([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_within_window():
    assert within_window(50, 10, 100) is True
    assert within_window(5, 10, 100) is False
    assert within_window(100, 100, 10) is True


def test_overlaps():
    assert overlaps(0, 10, 5, 15) is True
    assert overlaps(0, 10, 11, 20) is False
    assert overlaps(0, 10, 10, 20) is True


def test_age_buckets():
    out = age_buckets([10, 500, 5000], now=6000, boundaries=[100, 1000])
    assert out["0-100"] == 1
    assert out["100-1000"] == 1
    assert out[">1000"] == 1


def test_sequence_gaps():
    assert sequence_gaps([10, 20, 45]) == [10, 25]
    assert sequence_gaps([5]) == []
    assert sequence_gaps([]) == []
