"""اختبارات luna_merge_two_sorted — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_merge_two_sorted import (
    is_merged_sorted,
    median_of_merge,
    merge_in_place_style,
    merge_k_sorted,
    merge_two_sorted,
)


def test_merge():
    assert merge_two_sorted([1, 3, 5], [2, 4, 6]) == [1, 2, 3, 4, 5, 6]
    assert merge_two_sorted([], [1, 2]) == [1, 2]
    assert merge_two_sorted([], []) == []
    assert merge_two_sorted([1, 1, 2], [1]) == [1, 1, 1, 2]


def test_merge_k():
    assert merge_k_sorted([[1, 4], [2, 3], [0, 5]]) == [0, 1, 2, 3, 4, 5]
    assert merge_k_sorted([]) == []
    assert merge_k_sorted([[], [1]]) == [1]


def test_sources():
    merged = merge_in_place_style([1], [0])
    assert merged == [("R", 0), ("L", 1)]


def test_is_merged():
    assert is_merged_sorted([1, 2, 2, 3]) is True
    assert is_merged_sorted([2, 1]) is False
    assert is_merged_sorted([]) is True


def test_median():
    assert median_of_merge([1, 3], [2, 4]) == 2.5
    assert median_of_merge([5], []) == 5.0
    try:
        median_of_merge([], [])
        assert False, "expected ValueError"
    except ValueError:
        pass
