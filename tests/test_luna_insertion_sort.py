"""اختبارات luna_insertion_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_insertion_sort import (
    almost_sorted_score,
    binary_insertion_sort,
    insertion_index,
    insertion_into_copy,
    insertion_sort,
    shell_sort,
    shifts_count,
)


def test_insertion_basic():
    assert insertion_sort([3, 1, 2]) == [1, 2, 3]
    assert insertion_sort([]) == []
    assert insertion_sort([1]) == [1]
    assert insertion_sort([2, 2, 1]) == [1, 2, 2]


def test_insertion_no_mutation():
    original = [3, 1]
    insertion_sort(original)
    assert original == [3, 1]


def test_binary_insertion():
    assert binary_insertion_sort([4, 2, 3, 1]) == [1, 2, 3, 4]
    assert binary_insertion_sort([5, 5, 1]) == [1, 5, 5]


def test_shell_sort():
    assert shell_sort([9, 8, 3, 7, 5, 6, 4, 1]) == [1, 3, 4, 5, 6, 7, 8, 9]
    assert shell_sort([]) == []
    assert shell_sort([2, 1]) == [1, 2]


def test_insertion_index():
    assert insertion_index([1, 3, 5], 2) == 1
    assert insertion_index([1, 3, 5], 0) == 0
    assert insertion_index([1, 3, 5], 9) == 3
    assert insertion_index([1, 3, 3], 3) == 3


def test_shifts_count():
    assert shifts_count([1, 2, 3]) == 0
    assert shifts_count([3, 2, 1]) == 3
    assert shifts_count([2, 1]) == 1


def test_almost_sorted_score():
    assert almost_sorted_score([1, 2, 3]) == 0.0
    assert almost_sorted_score([3, 2, 1]) == 1.0
    assert almost_sorted_score([]) == 0.0


def test_insertion_into_copy():
    out = insertion_into_copy([1, 3], 2)
    assert out == [1, 2, 3]
    assert out != [1, 3]
