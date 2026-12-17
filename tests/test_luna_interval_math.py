"""اختبارات حساب الفترات: دمج، فجوات، تقاطع، واحتساب بلا ازدواج."""

import pytest

from modules.core.luna_interval_math import (
    Interval,
    IntervalError,
    gaps_within,
    intersect,
    merge_intervals,
    render_timeline,
    total_duration,
)


# -- البناء -------------------------------------------------------------------

def test_interval_validation():
    with pytest.raises(IntervalError) as empty:
        Interval(start=5, end=5)
    assert empty.value.code == "empty_interval"
    with pytest.raises(IntervalError) as reversed_range:
        Interval(start=10, end=4)
    assert reversed_range.value.code == "empty_interval"
    with pytest.raises(IntervalError) as out_of_range:
        Interval(start=-1, end=10)
    assert out_of_range.value.code == "bound_invalid"
    assert Interval(start=0, end=10).duration == 10


def test_contains_and_overlap_boundaries():
    interval = Interval(start=0, end=10)
    assert interval.contains(0) and interval.contains(9)
    assert not interval.contains(10)      # النهاية حصرية
    assert interval.overlaps(Interval(start=10, end=20)) is False  # الحافة لا تقاطع
    assert interval.overlaps(Interval(start=9, end=20)) is True
    assert interval.contains_interval(Interval(start=1, end=9))
    assert not interval.contains_interval(Interval(start=0, end=11))


# -- الدمج والمجاميع -----------------------------------------------------------

def test_merge_touching_and_nested():
    merged = merge_intervals([
        Interval(start=10, end=20),
        Interval(start=0, end=10),      # متلاصقة: تندمج
        Interval(start=5, end=7),       # محتواة
        Interval(start=30, end=40),
    ])
    assert merged == (Interval(start=0, end=20), Interval(start=30, end=40))


def test_total_duration_no_double_counting():
    assert total_duration([Interval(start=0, end=10), Interval(start=5, end=15)]) == 15
    assert total_duration([Interval(start=0, end=10), Interval(start=20, end=30)]) == 20
    assert total_duration([]) == 0


def test_intersect_exact_and_none():
    assert intersect(Interval(start=0, end=10), Interval(start=5, end=15)) == Interval(start=5, end=10)
    assert intersect(Interval(start=0, end=5), Interval(start=5, end=10)) is None
    with pytest.raises(IntervalError):
        intersect(Interval(start=0, end=5), "nope")  # type: ignore[arg-type]


# -- الفجوات ------------------------------------------------------------------

def test_gaps_within_finds_uncovered_spans():
    window = Interval(start=0, end=100)
    gaps = gaps_within([Interval(start=20, end=40), Interval(start=60, end=80)], window)
    assert gaps == (Interval(start=0, end=20), Interval(start=40, end=60), Interval(start=80, end=100))


def test_gaps_full_coverage_and_empty_inputs():
    window = Interval(start=0, end=50)
    assert gaps_within([Interval(start=10, end=30)], window) == (Interval(start=0, end=10), Interval(start=30, end=50))
    assert gaps_within([Interval(start=0, end=50)], window) == ()
    assert gaps_within([], window) == (window,)
    # تغطية تتجاوز النافذة تُقص منطقيًا بلا فجوات.
    assert gaps_within([Interval(start=0, end=100)], window) == ()
    with pytest.raises(IntervalError) as wrong_window:
        gaps_within([], "nope")  # type: ignore[arg-type]
    assert wrong_window.value.code == "window_invalid"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_timeline_deterministic_arabic():
    intervals = [Interval(start=5, end=15), Interval(start=0, end=5)]
    once = render_timeline(intervals, label="الجدول")
    assert once == render_timeline(intervals, label="الجدول")
    assert once.startswith("الجدول — مدمجة: 1 | المجموع: 15")
    assert "- [0, 15)" in once
    with pytest.raises(IntervalError) as bad_label:
        render_timeline(intervals, label="  ")
    assert bad_label.value.code == "label_invalid"
