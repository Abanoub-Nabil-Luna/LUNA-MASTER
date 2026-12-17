"""اختبارات luna_sorted_squares — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sorted_squares import (
    abs_sorted,
    count_negative_squares,
    merge_sorted_squares,
    sorted_squares,
    sorted_squares_naive,
)


def test_sorted_squares():
    assert sorted_squares([-4, -1, 0, 3, 10]) == [0, 1, 9, 16, 100]
    assert sorted_squares([-7, -3, 2, 3, 11]) == [4, 9, 9, 49, 121]
    assert sorted_squares([]) == []
    assert sorted_squares([5]) == [25]


def test_agreement():
    samples = [[-4, -1, 0, 3, 10], [-5, -3, -1], [0, 1, 2]]
    for sample in samples:
        assert sorted_squares(list(sample)) == sorted_squares_naive(list(sample))


def test_merge():
    assert merge_sorted_squares([-3, 1], [2, 4]) == [1, 4, 9, 16]
    assert merge_sorted_squares([], []) == []


def test_count_negative():
    assert count_negative_squares([-5, -2, 0, 3]) == 2
    assert count_negative_squares([1, 2]) == 0
    assert count_negative_squares([]) == 0


def test_abs_sort():
    assert abs_sorted([-5, 2, -1, 4]) == [-1, 2, -5, 4]
    assert abs_sorted([]) == []
