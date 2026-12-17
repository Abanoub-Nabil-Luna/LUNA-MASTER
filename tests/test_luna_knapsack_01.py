"""اختبارات luna_knapsack_01 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_knapsack_01 import (
    knapsack_01,
    knapsack_01_items,
    knapsack_fractional_max,
    subset_weight_possible,
)


def test_knapsack_01():
    assert knapsack_01([1, 3, 4, 5], [1, 4, 5, 7], 7) == 9
    assert knapsack_01([2, 2, 2], [3, 3, 3], 4) == 6
    assert knapsack_01([5], [10], 3) == 0
    assert knapsack_01([], [], 10) == 0


def test_items():
    value, picked = knapsack_01_items([1, 3, 4, 5], [1, 4, 5, 7], 7)
    assert value == 9
    assert sorted(picked) == [0, 1]


def test_fractional():
    assert knapsack_fractional_max([10, 20, 30], [60, 100, 120], 50) == 240.0
    assert knapsack_fractional_max([1], [5], 2) == 5.0
    assert knapsack_fractional_max([], [], 10) == 0.0


def test_bad_input():
    try:
        knapsack_01([1], [1, 2], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_subset_weight():
    assert subset_weight_possible([3, 34, 4, 12, 5, 2], 9) is True
    assert subset_weight_possible([3, 34, 4], 30) is False
    assert subset_weight_possible([], 0) is True
