"""اختبارات luna_unique_paths — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_unique_paths import (
    min_path_sum,
    paths_with_moves,
    unique_paths,
    unique_paths_with_obstacles,
)


def test_unique_paths():
    assert unique_paths(3, 7) == 28
    assert unique_paths(3, 2) == 3
    assert unique_paths(1, 1) == 1
    assert unique_paths(0, 5) == 0


def test_obstacles():
    grid = [
        [0, 0, 0],
        [0, 1, 0],
        [0, 0, 0],
    ]
    assert unique_paths_with_obstacles(grid) == 2
    assert unique_paths_with_obstacles([[1]]) == 0
    assert unique_paths_with_obstacles([[0]]) == 1
    assert unique_paths_with_obstacles([]) == 0


def test_min_sum():
    grid = [
        [1, 3, 1],
        [1, 5, 1],
        [4, 2, 1],
    ]
    assert min_path_sum(grid) == 7
    assert min_path_sum([[1, 2, 3]]) == 6
    assert min_path_sum([]) == 0


def test_paths_with_moves():
    assert paths_with_moves(2, 2, 1) == 2
    assert paths_with_moves(1, 1, 0) == 1
    assert paths_with_moves(3, 3, 2) == 4
    assert paths_with_moves(2, 2, 2) == 2
    assert paths_with_moves(1, 1, 1) == 0
    assert paths_with_moves(0, 3, 1) == 0
