"""اختبارات luna_flood_fill — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_flood_fill import (
    count_regions,
    flood_fill,
    island_perimeter,
    largest_region,
)


def test_fill():
    grid = [
        [1, 1, 0],
        [1, 0, 0],
        [0, 0, 1],
    ]
    filled = flood_fill(grid, 0, 0, 2)
    assert filled == [
        [2, 2, 0],
        [2, 0, 0],
        [0, 0, 1],
    ]
    assert grid[0][0] == 1  # النسخة الأصلية لم تتغير


def test_fill_same():
    grid = [[1]]
    assert flood_fill(grid, 0, 0, 1) == [[1]]


def test_fill_bad():
    try:
        flood_fill([[1]], 5, 0, 2)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_regions():
    grid = [
        [1, 1, 0, 0],
        [1, 0, 0, 1],
        [0, 0, 1, 1],
    ]
    assert count_regions(grid) == 2
    assert count_regions([], 1) == 0
    assert count_regions([[0, 0]]) == 0


def test_largest():
    grid = [
        [0, 1, 1],
        [0, 1, 0],
        [1, 0, 0],
    ]
    assert largest_region(grid) == 3
    assert largest_region([[0]]) == 0


def test_perimeter():
    assert island_perimeter([[1]]) == 4
    assert island_perimeter([[1, 1]]) == 6
    assert island_perimeter([[0]]) == 0
