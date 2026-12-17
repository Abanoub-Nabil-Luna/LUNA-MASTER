"""اختبارات luna_cocktail_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cocktail_sort import (
        bubble_passes_needed,
        cocktail_sort,
        nearly_sorted_distance,
)


def test_cocktail_sort():
        assert cocktail_sort([5, 1, 4, 2, 8]) == [1, 2, 4, 5, 8]
        assert cocktail_sort([]) == []
        assert cocktail_sort([7]) == [7]


def test_cocktail_turtle():
        assert cocktail_sort([2, 3, 4, 5, 1]) == [1, 2, 3, 4, 5]


def test_bubble_passes():
        assert bubble_passes_needed([1, 2, 3]) == 1
        assert bubble_passes_needed([3, 2, 1]) == 3
        assert bubble_passes_needed([]) == 0


def test_nearly_sorted():
        assert nearly_sorted_distance([1, 3, 2, 4]) == 1
        assert nearly_sorted_distance([1, 2, 3]) == 0
