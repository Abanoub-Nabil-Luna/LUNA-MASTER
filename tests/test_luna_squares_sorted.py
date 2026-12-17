"""اختبارات luna_squares_sorted — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_squares_sorted import (
    count_negative_squares,
    largest_square,
    smallest_square,
    sorted_abs_merge,
    sorted_squares,
    squares_in_range,
)


def test_sorted_squares():
    assert sorted_squares([-4, -1, 0, 3, 10]) == [0, 1, 9, 16, 100]
    assert sorted_squares([-7, -3, 2, 3, 11]) == [4, 9, 9, 49, 121]
    assert sorted_squares([]) == []
    assert sorted_squares([5]) == [25]
    assert sorted_squares([-2, -1]) == [1, 4]


def test_abs_merge():
    assert sorted_abs_merge([3, -1, 2]) == [1, 4, 9]
    assert sorted_abs_merge([]) == []


def test_in_range():
    assert squares_in_range([-4, -1, 0, 3, 10], 1, 20) == [1, 9, 16]
    assert squares_in_range([-4, 4], 0, 0) == []


def test_negatives():
    assert count_negative_squares([-1, -2, 3]) == 2
    assert count_negative_squares([1, 2]) == 0


def test_extremes():
    assert largest_square([-5, 2, 3]) == 25
    assert smallest_square([-5, 2, 3]) == 4
    assert largest_square([]) is None
