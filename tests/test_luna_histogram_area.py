"""اختبارات luna_histogram_area — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_histogram_area import (
    histogram_levels,
    largest_rectangle,
    maximal_square,
    trapping_water,
)


def test_largest_rect():
    assert largest_rectangle([2, 1, 5, 6, 2, 3]) == 10
    assert largest_rectangle([2, 4]) == 4
    assert largest_rectangle([]) == 0
    assert largest_rectangle([5]) == 5


def test_maximal_square():
    matrix = [
        [1, 0, 1, 0, 0],
        [1, 0, 1, 1, 1],
        [1, 1, 1, 1, 1],
        [1, 0, 0, 1, 0],
    ]
    assert maximal_square(matrix) == 4
    assert maximal_square([[0]]) == 0
    assert maximal_square([]) == 0


def test_trapping():
    assert trapping_water([0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]) == 6
    assert trapping_water([4, 2, 0, 3, 2, 5]) == 9
    assert trapping_water([1, 2]) == 0
    assert trapping_water([]) == 0


def test_levels():
    assert histogram_levels([1, 3, 2]) == 3
    assert histogram_levels([]) == 0
