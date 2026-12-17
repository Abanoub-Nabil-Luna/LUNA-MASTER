"""اختبارات luna_kth_smallest — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kth_smallest import (
    kth_largest,
    kth_smallest,
    largest_k,
    median_unsorted,
    quick_select,
    smallest_k,
)


def test_kth_smallest():
    assert kth_smallest([7, 10, 4, 3, 20, 15], 3) == 7
    assert kth_smallest([1], 1) == 1
    try:
        kth_smallest([1], 5)
        assert False
    except IndexError:
        pass


def test_kth_largest():
    assert kth_largest([7, 10, 4, 3, 20, 15], 3) == 10
    assert kth_largest([2, 2], 1) == 2


def test_smallest_largest_k():
    assert smallest_k([5, 1, 3], 2) == [1, 3]
    assert largest_k([5, 1, 3], 2) == [5, 3]
    assert smallest_k([1], 0) == []


def test_median():
    assert median_unsorted([3, 1, 2]) == 2
    assert median_unsorted([4, 1, 3, 2]) == 2.5
    try:
        median_unsorted([])
        assert False
    except ValueError:
        pass


def test_quick_select():
    values = [7, 10, 4, 3, 20, 15]
    assert quick_select(values, 1) == 3
    assert quick_select(values, 6) == 20
    assert quick_select(values, 3) == 7

