"""اختبارات luna_max_histogram — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_max_histogram import (
    max_histogram_area,
    max_rectangle_matrix,
    max_sliding_window,
    prefix_max,
    suffix_max,
)


def test_area():
    assert max_histogram_area([2, 1, 5, 6, 2, 3]) == 10
    assert max_histogram_area([6, 2, 5, 4, 5, 1, 6]) == 12
    assert max_histogram_area([]) == 0
    assert max_histogram_area([3]) == 3


def test_matrix():
    matrix = [
        [1, 0, 1, 0, 0],
        [1, 0, 1, 1, 1],
        [1, 1, 1, 1, 1],
        [1, 0, 0, 1, 0],
    ]
    assert max_rectangle_matrix(matrix) == 6
    assert max_rectangle_matrix([[0]]) == 0
    assert max_rectangle_matrix([[1]]) == 1
    assert max_rectangle_matrix([]) == 0


def test_prefix_suffix():
    assert prefix_max([2, 1, 3, 1]) == [2, 2, 3, 3]
    assert prefix_max([]) == []
    assert suffix_max([2, 1, 3, 1]) == [3, 3, 3, 1]
    assert suffix_max([]) == []


def test_window():
    assert max_sliding_window([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
    assert max_sliding_window([1], 1) == [1]
    assert max_sliding_window([1, 2], 5) == []
    assert max_sliding_window([4, 2], 0) == []
