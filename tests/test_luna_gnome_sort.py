"""اختبارات luna_gnome_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_gnome_sort import (
        gnome_sort,
        gnome_sort_with_steps,
        is_sorted,
        sorted_until_first_drop,
)


def test_gnome_sort():
        assert gnome_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
        assert gnome_sort([]) == []
        assert gnome_sort([1]) == [1]


def test_gnome_sort_reverse():
        assert gnome_sort([1, 3, 2], reverse=True) == [3, 2, 1]


def test_gnome_steps():
        values, stats = gnome_sort_with_steps([3, 1, 2])
        assert values == [1, 2, 3]
        assert stats["swaps"] == 2
        assert stats["comparisons"] >= 3


def test_is_sorted():
        assert is_sorted([1, 2, 2, 3]) is True
        assert is_sorted([2, 1]) is False
        assert is_sorted([]) is True


def test_sorted_prefix():
        assert sorted_until_first_drop([1, 2, 3, 0]) == 3
        assert sorted_until_first_drop([]) == 0
        assert sorted_until_first_drop([5]) == 1
