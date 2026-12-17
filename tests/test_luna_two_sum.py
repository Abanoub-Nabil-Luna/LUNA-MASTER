"""اختبارات luna_two_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_two_sum import (
    closest_pair_sum,
    two_sum,
    two_sum_all_pairs,
    two_sum_count,
    two_sum_sorted,
)


def test_two_sum():
    assert sorted(two_sum([2, 7, 11, 15], 9)) == [0, 1]
    assert sorted(two_sum([3, 2, 4], 6)) == [1, 2]
    assert sorted(two_sum([3, 3], 6)) == [0, 1]
    assert two_sum([1, 2], 99) is None
    assert two_sum([], 5) is None


def test_all_pairs():
    assert two_sum_all_pairs([1, 2, 3, 4, 3], 6) == [(2, 4), (3, 3)]
    assert two_sum_all_pairs([], 1) == []
    assert two_sum_all_pairs([0, 0], 0) == [(0, 0)]


def test_sorted():
    assert two_sum_sorted([1, 2, 3, 4, 6], 6) == [1, 3]
    assert two_sum_sorted([1, 2], 99) is None
    assert two_sum_sorted([], 0) is None


def test_count():
    assert two_sum_count([1, 1, 1], 2) == 3
    assert two_sum_count([1, 2, 3], 3) == 1
    assert two_sum_count([1, 2], 99) == 0


def test_closest():
    assert closest_pair_sum([1, 3, 5, 8], 10) == 9
    assert closest_pair_sum([2, 2], 4) == 4


def test_closest_bad():
    try:
        closest_pair_sum([1], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass
