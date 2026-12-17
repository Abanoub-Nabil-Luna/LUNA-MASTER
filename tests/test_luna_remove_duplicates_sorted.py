"""اختبارات luna_remove_duplicates_sorted — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_remove_duplicates_sorted import (
    dedupe_count,
    dedupe_with_counts,
    is_dedup_sorted,
    remove_duplicates,
    remove_duplicates_twice,
)


def test_remove():
    assert remove_duplicates([1, 1, 2, 2, 3]) == [1, 2, 3]
    assert remove_duplicates([]) == []
    assert remove_duplicates([5, 5, 5]) == [5]
    assert remove_duplicates([1, 2, 3]) == [1, 2, 3]


def test_twice():
    assert remove_duplicates_twice([1, 1, 1, 2, 2, 3]) == [1, 1, 2, 2, 3]
    assert remove_duplicates_twice([1, 1, 1, 1]) == [1, 1]
    assert remove_duplicates_twice([]) == []


def test_count():
    assert dedupe_count([1, 1, 2, 3, 3]) == 3
    assert dedupe_count([]) == 0
    assert dedupe_count([7]) == 1


def test_with_counts():
    assert dedupe_with_counts([1, 1, 2]) == [(1, 2), (2, 1)]
    assert dedupe_with_counts([]) == []


def test_sorted_check():
    assert is_dedup_sorted([1, 2, 3]) is True
    assert is_dedup_sorted([1, 1]) is False
    assert is_dedup_sorted([2, 1]) is False
