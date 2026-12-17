"""اختبارات luna_quick_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_quick_sort import (
        median_quick,
        nth_smallest,
        partition_lomuto,
        quick_sort,
        quicksort_inplace_steps,
)


def test_quick_sort_basic():
        assert quick_sort([3, 1, 2]) == [1, 2, 3]
        assert quick_sort([]) == []
        assert quick_sort([2]) == [2]


def test_quick_sort_key():
        words = ["ccc", "a", "bb"]
        assert quick_sort(words, key=len) == ["a", "bb", "ccc"]


def test_quick_sort_reverse():
        assert quick_sort([1, 3, 2], reverse=True) == [3, 2, 1]


def test_partition_lomuto():
        values, pivot_index = partition_lomuto([3, 8, 2, 5, 1], 0, 4)
        assert pivot_index == 1
        assert values[:pivot_index] == [1, 2]
        assert values[pivot_index] == 3


def test_nth_smallest():
        assert nth_smallest([5, 1, 9, 3], 2) == 3
        assert nth_smallest([7], 1) == 7


def test_nth_smallest_bad():
        try:
                nth_smallest([1, 2], 5)
                assert False, "expected IndexError"
        except IndexError:
                pass


def test_median_quick():
        assert median_quick([1, 2, 3]) == 2
        assert median_quick([1, 2]) == 1.5


def test_quicksort_steps():
        values, steps = quicksort_inplace_steps([3, 1, 2])
        assert values == [1, 2, 3]
        assert steps >= 1
