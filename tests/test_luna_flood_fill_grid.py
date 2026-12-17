"""اختبارات luna_flood_fill_grid — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_flood_fill_grid import (
    count_islands,
    flood_fill,
    region_size,
)


def test_fill_center():
    grid = [
        [1, 1, 0],
        [1, 0, 0],
        [0, 0, 1],
    ]
    filled = flood_fill(grid, 0, 0, 9)
    assert filled == [
        [9, 9, 0],
        [9, 0, 0],
        [0, 0, 1],
    ]


def test_same_value_noop():
    grid = [[2, 2], [2, 2]]
    assert flood_fill(grid, 0, 0, 2) == grid


def test_errors():
    try:
        flood_fill([[1]], 5, 0, 9)
        assert False
    except IndexError:
        pass
    try:
        flood_fill([], 0, 0, 9)
        assert False
    except ValueError:
        pass


def test_islands():
    grid = [
        [1, 1, 0, 0],
        [1, 0, 0, 1],
        [0, 0, 1, 1],
        [0, 0, 0, 0],
    ]
    assert count_islands(grid) == 2
    assert count_islands([]) == 0
    assert count_islands([[0, 0], [0, 0]]) == 0


def test_region():
    grid = [
        [1, 1, 0],
        [0, 1, 0],
        [0, 0, 0],
    ]
    assert region_size(grid, 0, 0) == 3
