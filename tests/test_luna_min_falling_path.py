"""اختبارات luna_min_falling_path — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_min_falling_path import (
    falling_path_count_below,
    max_falling_path_sum,
    min_falling_path_strict,
    min_falling_path_sum,
)

GRID = [
    [2, 1, 3],
    [6, 5, 4],
    [7, 8, 9],
]


def test_min():
    assert min_falling_path_sum(GRID) == 13
    assert min_falling_path_sum([[1, 2, 3], [4, 5, 6]]) == 5
    assert min_falling_path_sum([]) == 0
    assert min_falling_path_sum([[9]]) == 9


def test_strict_same():
    assert min_falling_path_strict(GRID) == 13


def test_max():
    assert max_falling_path_sum(GRID) == 17
    assert max_falling_path_sum([[1], [2]]) == 3
    assert max_falling_path_sum([]) == 0


def test_count_below():
    assert falling_path_count_below(GRID, 13) == 3
    assert falling_path_count_below(GRID, 0) == 0
    assert falling_path_count_below([], 5) == 0
