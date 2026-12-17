"""اختبارات luna_number_of_islands — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_number_of_islands import (
    count_islands,
    island_grid_from_cells,
    island_sizes,
    max_island_area,
)

GRID = [
    [1, 1, 0, 0, 0],
    [1, 1, 0, 0, 0],
    [0, 0, 1, 0, 0],
    [0, 0, 0, 1, 1],
]


def test_count():
    assert count_islands(GRID) == 3
    assert count_islands([]) == 0
    assert count_islands([[0, 0]]) == 0
    assert count_islands([[1]]) == 1


def test_sizes():
    assert island_sizes(GRID) == [4, 1, 2]
    assert island_sizes([[0]]) == []


def test_max_area():
    assert max_island_area(GRID) == 4
    assert max_island_area([[0]]) == 0


def test_build():
    grid = island_grid_from_cells([(0, 0), (1, 1)], 2, 2)
    assert grid == [[1, 0], [0, 1]]
    assert count_islands(grid) == 2


def test_build_bad():
    try:
        island_grid_from_cells([(9, 9)], 2, 2)
        assert False, "expected IndexError"
    except IndexError:
        pass
