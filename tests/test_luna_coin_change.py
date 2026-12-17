"""اختبارات luna_coin_change — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_coin_change import (
    count_sequences,
    count_ways,
    min_coins,
    min_coins_solution,
)


def test_min_coins():
    assert min_coins([1, 2, 5], 11) == 3
    assert min_coins([2], 3) == -1
    assert min_coins([1], 0) == 0
    assert min_coins([186, 419, 83, 408], 6249) == 20
    assert min_coins([], 5) == -1
    assert min_coins([5], -1) == -1


def test_min_coins_solution():
    picked = min_coins_solution([1, 2, 5], 11)
    assert sorted(picked) == [1, 5, 5]
    assert min_coins_solution([2], 3) is None
    assert min_coins_solution([3], 0) == []


def test_count_ways():
    assert count_ways([1, 2, 3], 4) == 4
    assert count_ways([2], 3) == 0
    assert count_ways([7], 7) == 1
    assert count_ways([1, 2], 0) == 1


def test_count_sequences():
    assert count_sequences([1, 2], 3) == 3
    assert count_sequences([2], 3) == 0
    assert count_sequences([1, 2, 3], 4) == 7
