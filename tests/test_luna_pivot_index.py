"""اختبارات luna_pivot_index — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pivot_index import (
    all_pivot_indices,
    left_sum_right_sum,
    pivot_index,
)


def test_pivot():
    assert pivot_index([1, 7, 3, 6, 5, 6]) == 3
    assert pivot_index([1, 2, 3]) == -1
    assert pivot_index([2, 1, -1]) == 0
    assert pivot_index([]) == -1
    assert pivot_index([0]) == 0


def test_all_pivots():
    assert all_pivot_indices([0, 0, 0]) == [0, 1, 2]
    assert all_pivot_indices([1, 2, 3]) == []


def test_sides():
    left, right = left_sum_right_sum([1, 7, 3, 6, 5, 6], 3)
    assert left == 11
    assert right == 11


def test_sides_bad():
    try:
        left_sum_right_sum([1], 5)
        assert False, "expected IndexError"
    except IndexError:
        pass
