"""اختبارات luna_power_set — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_power_set import (
    all_subsequences,
    count_subsets_with_sum,
    permutations_of,
    power_set,
    subsets_of_size,
)


def test_power_set():
    assert power_set([1, 2]) == [[], [1], [2], [1, 2]]
    assert power_set([]) == [[]]
    assert len(power_set([1, 2, 3])) == 8


def test_subsets_size():
    assert subsets_of_size([1, 2, 3], 2) == [[1, 2], [1, 3], [2, 3]]
    assert subsets_of_size([1], 0) == [[]]
    assert subsets_of_size([1], 5) == []
    assert subsets_of_size([1, 2], 1) == [[1], [2]]


def test_permutations():
    assert permutations_of([1, 2]) == [[1, 2], [2, 1]]
    assert permutations_of([1, 2, 3], k=2) == [[1, 2], [1, 3], [2, 1], [2, 3], [3, 1], [3, 2]]
    assert permutations_of([1], k=5) == []
    assert permutations_of([], k=0) == [[]]


def test_subsequences():
    subs = all_subsequences("ab")
    assert subs == ["", "a", "ab", "b"]
    assert all_subsequences("") == [""]


def test_count_sum():
    assert count_subsets_with_sum([1, 2, 3], 3) == 2
    assert count_subsets_with_sum([2], 3) == 0
    assert count_subsets_with_sum([1, 2], -1) == 0
    assert count_subsets_with_sum([], 0) == 1
