"""اختبارات luna_bubble_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bubble_sort import (
    bubble_sort,
    bubble_sort_stats,
    cocktail_sort,
    gnome_sort,
    is_sorted,
    odd_even_sort,
    stability_check,
    swap_count_to_sorted,
)


def test_bubble_sort_basic():
    assert bubble_sort([3, 1, 2]) == [1, 2, 3]
    assert bubble_sort([5, 4, 3, 2, 1]) == [1, 2, 3, 4, 5]
    assert bubble_sort([]) == []
    assert bubble_sort([1]) == [1]


def test_bubble_sort_descending():
    assert bubble_sort([1, 3, 2], descending=True) == [3, 2, 1]


def test_bubble_sort_does_not_mutate():
    original = [3, 1, 2]
    bubble_sort(original)
    assert original == [3, 1, 2]


def test_bubble_sort_stats():
    items, swaps, comparisons = bubble_sort_stats([2, 1])
    assert items == [1, 2]
    assert swaps == 1
    assert comparisons == 1


def test_bubble_sort_stats_sorted_input():
    items, swaps, comparisons = bubble_sort_stats([1, 2, 3])
    assert swaps == 0
    assert comparisons == 2


def test_cocktail_sort():
    assert cocktail_sort([5, 1, 4, 2, 8]) == [1, 2, 4, 5, 8]
    assert cocktail_sort([2, 3, 4, 5, 1]) == [1, 2, 3, 4, 5]


def test_gnome_sort():
    assert gnome_sort([3, 2, 1]) == [1, 2, 3]
    assert gnome_sort([]) == []


def test_odd_even_sort():
    assert odd_even_sort([4, 3, 2, 1]) == [1, 2, 3, 4]
    assert odd_even_sort([1]) == [1]


def test_is_sorted():
    assert is_sorted([1, 2, 3]) is True
    assert is_sorted([1, 3, 2]) is False
    assert is_sorted([3, 2, 1], descending=True) is True
    assert is_sorted([]) is True


def test_swap_count():
    assert swap_count_to_sorted([2, 1]) == 1
    assert swap_count_to_sorted([3, 2, 1]) == 3
    assert swap_count_to_sorted([1, 2, 3]) == 0


def test_stability():
    pairs = [(1, "a"), (1, "b"), (0, "c")]
    assert stability_check(pairs) is True
