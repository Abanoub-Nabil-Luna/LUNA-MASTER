"""اختبارات luna_selection_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_selection_sort import (
        argmax,
        argmin,
        k_extremes,
        selection_sort,
        selection_steps,
)


def test_selection_sort():
        assert selection_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
        assert selection_sort([]) == []
        assert selection_sort([2]) == [2]


def test_selection_sort_key():
        assert selection_sort(["ccc", "a", "bb"], key=len) == ["a", "bb", "ccc"]


def test_selection_sort_reverse():
        assert selection_sort([1, 3, 2], reverse=True) == [3, 2, 1]


def test_selection_steps():
        values, swaps = selection_steps([3, 1, 2])
        assert values == [1, 2, 3]
        assert swaps == 2


def test_argmin_argmax():
        assert argmin([4, 1, 7]) == 1
        assert argmax([4, 1, 7]) == 2


def test_arg_empty():
        try:
            argmin([])
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_k_extremes():
        assert k_extremes([9, 1, 5, 3], 2) == [1, 3]
        assert k_extremes([9, 1, 5, 3], 2, largest=True) == [9, 5]
