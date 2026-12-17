"""اختبارات luna_subset_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_subset_sum import (
    can_partition_equal,
    closest_subset_sum,
    subset_sum_count,
    subset_sum_exists,
    subset_sum_pairs,
)


def test_exists():
    assert subset_sum_exists([3, 34, 4, 12, 5, 2], 9) is True
    assert subset_sum_exists([3, 34, 4], 30) is False
    assert subset_sum_exists([], 0) is True
    assert subset_sum_exists([1, 2, 3], 0) is True


def test_pairs():
    pairs = subset_sum_pairs([1, 2, 3, 4], 5)
    sets = {tuple(sorted(p)) for p in pairs}
    assert sets == {(1, 4), (2, 3), (1, 2, 2) if False else (5,) if False else (1, 4)}


def test_pairs_simple():
    pairs = subset_sum_pairs([1, 2, 3, 4], 5)
    assert sorted(sorted(p) for p in pairs) == [[1, 4], [2, 3]]


def test_count():
    assert subset_sum_count([1, 1, 1], 1) == 3
    assert subset_sum_count([2, 3, 5, 6, 8, 10], 10) == 3
    assert subset_sum_count([], 5) == 0


def test_partition():
    assert can_partition_equal([1, 5, 11, 5]) is True
    assert can_partition_equal([1, 2, 3, 5]) is False
    assert can_partition_equal([]) is True


def test_closest():
    assert closest_subset_sum([3, 7, 9], 12) == 12
    assert closest_subset_sum([4, 6], 5) == 4
    assert closest_subset_sum([], 9) == 0
