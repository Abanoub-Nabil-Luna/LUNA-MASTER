"""اختبارات luna_interval_merge — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_interval_merge import (
    clip,
    contains,
    covers,
    gaps,
    intersection,
    merge,
    subtract,
    total_coverage,
    union,
    validate_intervals,
)


def test_validate_rejects_inverted():
    try:
        validate_intervals([(3, 1)])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_merge_overlapping():
    assert merge([(1, 4), (2, 5)]) == [(1.0, 5.0)]


def test_merge_touching():
    assert merge([(1, 2), (2, 3)]) == [(1.0, 3.0)]


def test_merge_disjoint():
    assert merge([(1, 2), (4, 5)]) == [(1.0, 2.0), (4.0, 5.0)]


def test_merge_gap_param():
    assert merge([(1, 2), (2.5, 3)], gap=0.5) == [(1.0, 3.0)]
    assert merge([(1, 2), (2.5, 3)], gap=0.4) == [(1.0, 2.0), (2.5, 3.0)]


def test_merge_empty():
    assert merge([]) == []


def test_merge_nested():
    assert merge([(1, 10), (2, 3), (4, 5)]) == [(1.0, 10.0)]


def test_intersection():
    assert intersection([(1, 5), (8, 10)], [(2, 6), (9, 12)]) == [(2.0, 5.0), (9.0, 10.0)]


def test_intersection_disjoint():
    assert intersection([(1, 2)], [(3, 4)]) == []


def test_union():
    assert union([(1, 2), (2.5, 3)], [(1.5, 2.75)]) == [(1.0, 3.0)]


def test_subtract():
    assert subtract([(1, 10)], [(3, 5)]) == [(1.0, 3.0), (5.0, 10.0)]


def test_subtract_full_cover():
    assert subtract([(1, 10)], [(0, 20)]) == []


def test_subtract_disjoint():
    assert subtract([(1, 2), (5, 6)], [(3, 4)]) == [(1.0, 2.0), (5.0, 6.0)]


def test_total_coverage():
    assert total_coverage([(1, 3), (2, 5), (7, 8)]) == 6.0
    assert total_coverage([]) == 0


def test_gaps():
    assert gaps([(1, 2), (4, 5)]) == [(2.0, 4.0)]


def test_gaps_with_bounds():
    assert gaps([(2, 3)], bounds=(0, 5)) == [(0.0, 2.0), (3.0, 5.0)]


def test_gaps_full():
    assert gaps([(0, 5)], bounds=(0, 5)) == []


def test_contains():
    assert contains([(1, 3)], 2) is True
    assert contains([(1, 3)], 3.5) is False


def test_covers():
    assert covers([(1, 3), (2.5, 4)], (1, 4)) is True
    assert covers([(1, 2)], (1, 4)) is False


def test_clip():
    assert clip([(0, 5), (8, 10)], (2, 9)) == [(2.0, 5.0), (8.0, 9.0)]
