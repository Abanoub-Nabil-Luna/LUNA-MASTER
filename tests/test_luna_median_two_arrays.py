"""اختبارات luna_median_two_arrays — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_median_two_arrays import (
    median_of_sorted,
    median_two_arrays,
    median_two_arrays_kth,
    running_median,
)


def test_median_sorted():
    assert median_of_sorted([1, 3]) == 2.0
    assert median_of_sorted([1, 2, 3]) == 2.0
    assert median_of_sorted([5]) == 5.0


def test_median_sorted_bad():
    try:
        median_of_sorted([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_two_arrays():
    assert median_two_arrays([1, 3], [2]) == 2.0
    assert median_two_arrays([1, 2], [3, 4]) == 2.5
    assert median_two_arrays([], [1]) == 1.0


def test_kth_agrees():
    samples = [([1, 3], [2]), ([1, 2], [3, 4]), ([0, 0], [0, 0]), ([5], [1, 2, 3])]
    for left, right in samples:
        assert median_two_arrays(left, right) == median_two_arrays_kth(left, right)


def test_running():
    result = running_median([2, 1, 5, 7, 2, 0, 5])
    assert result[0] == 2.0
    assert result[1] == 1.5
    assert len(result) == 7
    assert running_median([]) == []
