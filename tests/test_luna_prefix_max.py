"""اختبارات luna_prefix_max — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_prefix_max import (
    count_range_sums_leq,
    equilibrium_index,
    prefix_sums,
    prefix_xor,
    range_sum,
    weighted_prefix,
)


def test_prefix_sums():
    assert prefix_sums([1, 2, 3]) == [1, 3, 6]
    assert prefix_sums([]) == []
    assert prefix_sums([-1, 1]) == [-1, 0]


def test_range_sum():
    values = [1, 2, 3, 4, 5]
    assert range_sum(values, 1, 3) == 9
    assert range_sum(values, 0, 4) == 15
    assert range_sum(values, 2, 2) == 3


def test_range_bad():
    try:
        range_sum([1], 0, 5)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_count_leq():
    assert count_range_sums_leq([1, 2], 3) == 3
    assert count_range_sums_leq([5], 1) == 0


def test_equilibrium():
    assert equilibrium_index([1, 3, 5, 2, 2]) == 2
    assert equilibrium_index([1, 2, 3]) == -1
    assert equilibrium_index([0]) == 0


def test_weighted():
    assert weighted_prefix([1, 2, 3], [10, 10, 10]) == [10, 30, 60]


def test_weighted_bad():
    try:
        weighted_prefix([1], [1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_xor():
    assert prefix_xor([1, 2, 3]) == [1, 3, 0]
    assert prefix_xor([]) == []
