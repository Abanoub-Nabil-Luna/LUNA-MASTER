"""اختبارات luna_subarray_sum_k — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_subarray_sum_k import (
    longest_subarray_sum_k,
    subarray_sum_bruteforce,
    subarray_sum_count,
    subarray_sum_zero,
)


def test_count():
    assert subarray_sum_count([1, 1, 1], 2) == 2
    assert subarray_sum_count([1, 2, 3], 3) == 2
    assert subarray_sum_count([], 5) == 0
    assert subarray_sum_count([3, 4, 7, 2, -3, 1, 4, 2], 7) == 4


def test_bruteforce_agrees():
    samples = [([1, 2, 3], 3), ([1, 1, 1], 2), ([5], 0)]
    for values, target in samples:
        assert subarray_sum_count(values, target) == subarray_sum_bruteforce(values, target)


def test_longest():
    assert longest_subarray_sum_k([1, -1, 5, -2, 3], 3) == 4
    assert longest_subarray_sum_k([-2, -1, 2, 1], 1) == 2
    assert longest_subarray_sum_k([], 1) == 0


def test_zero():
    assert subarray_sum_zero([1, 2, -3, 4]) == [1, 2, -3]
    assert subarray_sum_zero([1, 2, 3]) is None
    assert subarray_sum_zero([]) is None
