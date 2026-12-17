"""اختبارات luna_range_overlap — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_range_overlap import (
    do_overlap,
    overlap_interval,
    overlap_length,
    overlapping_pairs,
    union_length,
)


def test_length():
    assert overlap_length((1, 5), (4, 8)) == 2
    assert overlap_length((1, 3), (5, 7)) == 0
    assert overlap_length((1, 5), (1, 5)) == 5


def test_do_overlap():
    assert do_overlap((1, 5), (5, 8), touch_counts=True) is True
    assert do_overlap((1, 5), (5, 8)) is False
    assert do_overlap((1, 5), (3, 4)) is True
    assert do_overlap((1, 5), (6, 9)) is False


def test_interval():
    assert overlap_interval((1, 5), (4, 8)) == (4, 5)
    assert overlap_interval((1, 3), (5, 7)) is None


def test_union():
    assert union_length([(1, 3), (2, 5), (7, 8)]) == 7
    assert union_length([]) == 0
    assert union_length([(1, 1)]) == 1


def test_pairs():
    intervals = [(1, 5), (4, 8), (10, 12)]
    assert overlapping_pairs(intervals) == 1
    assert overlapping_pairs([]) == 0


def test_bad():
    try:
        overlap_length((5, 1), (1, 2))
        assert False, "expected ValueError"
    except ValueError:
        pass
