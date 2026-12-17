"""اختبارات luna_coin_paths — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_coin_paths import (
    coin_change_min_paths,
    coin_grid_paths,
    coin_paths_count,
    coin_paths_list,
)


def test_count():
    assert coin_paths_count([1, 2, 3], 4) == 4
    assert coin_paths_count([2], 3) == 0
    assert coin_paths_count([7], 7) == 1
    assert coin_paths_count([], 0) == 1
    assert coin_paths_count([1], -1) == 0


def test_paths_list():
    paths = coin_paths_list([1, 2], 3)
    assert sorted(paths) == [[1, 1, 1], [1, 2]]
    assert coin_paths_list([5], 3) == []


def test_min_paths():
    assert coin_change_min_paths([1, 2, 5], 11) == [1, 5, 5]
    assert coin_change_min_paths([2], 3) is None
    assert coin_change_min_paths([3], 0) == []


def test_grid():
    assert coin_grid_paths(3, 3) == 6
    assert coin_grid_paths(1, 1) == 1
    assert coin_grid_paths(0, 5) == 0
