"""اختبارات luna_sorted_list_merge — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sorted_list_merge import (
    diff_sorted,
    intersect_sorted,
    is_sorted,
    merge_k_sorted,
    merge_overlapping_ranges,
    merge_two_sorted,
)


def test_merge_two():
    assert merge_two_sorted([1, 3, 5], [2, 4, 6]) == [1, 2, 3, 4, 5, 6]
    assert merge_two_sorted([], [1, 2]) == [1, 2]
    assert merge_two_sorted([], []) == []


def test_merge_k():
    lists = [[1, 4, 7], [2, 5, 8], [3, 6, 9]]
    assert merge_k_sorted(lists) == list(range(1, 10))
    assert merge_k_sorted([]) == []
    assert merge_k_sorted([[], []]) == []


def test_intersect():
    assert intersect_sorted([1, 2, 3, 4], [2, 4, 6]) == [2, 4]
    assert intersect_sorted([1, 1, 2], [1, 2]) == [1, 2]


def test_diff():
    assert diff_sorted([1, 2, 3, 4], [2, 4]) == [1, 3]
    assert diff_sorted([1, 2], []) == [1, 2]


def test_is_sorted():
    assert is_sorted([1, 2, 3]) is True
    assert is_sorted([3, 2, 1], descending=True) is True
    assert is_sorted([2, 1]) is False


def test_overlapping():
    ranges = [(1, 3), (2, 6), (8, 10), (9, 12)]
    assert merge_overlapping_ranges(ranges) == [(1, 6), (8, 12)]
    assert merge_overlapping_ranges([]) == []
