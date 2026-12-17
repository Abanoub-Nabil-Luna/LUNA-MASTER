"""اختبارات luna_overlap_detector — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_overlap_detector import (
    covered_length,
    find_overlaps,
    gap_list,
    intersection,
    intervals_overlap,
    union_all,
)


def test_overlap():
    assert intervals_overlap((1, 5), (4, 8)) is True
    assert intervals_overlap((1, 5), (5, 8)) is False
    assert intervals_overlap((1, 5), (6, 8)) is False


def test_invalid_interval():
    try:
        intervals_overlap((5, 1), (2, 3))
        assert False
    except ValueError:
        pass


def test_find_overlaps():
    pairs = find_overlaps([(1, 5), (4, 8), (9, 10)])
    assert pairs == [(0, 1)]
    assert find_overlaps([]) == []


def test_intersection():
    assert intersection((1, 5), (4, 8)) == (4, 5)
    assert intersection((1, 2), (3, 4)) is None


def test_union():
    assert union_all([(1, 3), (2, 4), (5, 6)]) == [(1, 4), (5, 6)]
    assert union_all([]) == []


def test_covered_gaps():
    assert covered_length([(1, 3), (2, 4)]) == 3
    assert gap_list([(1, 3), (5, 6)], start=0, end=8) == [(0, 1), (3, 5), (6, 8)]
