"""اختبارات luna_two_pointers — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_two_pointers import (
        container_with_most_water,
        count_pairs_with_sum,
        is_palindrome_two_pointer,
        merge_sorted_inplace,
        remove_duplicates_sorted,
        two_sum_sorted,
)


def test_two_sum_sorted():
        assert two_sum_sorted([1, 2, 3, 4, 6], 6) == (1, 3)
        assert two_sum_sorted([1, 3], 10) is None


def test_count_pairs():
        assert count_pairs_with_sum([1, 1, 2, 2, 3], 4) == 3
        assert count_pairs_with_sum([1, 2, 3], 100) == 0


def test_remove_duplicates():
        assert remove_duplicates_sorted([1, 1, 2, 2, 3]) == [1, 2, 3]
        assert remove_duplicates_sorted([]) == []


def test_merge_sorted_inplace():
        assert merge_sorted_inplace([1, 3, 5], [2, 4]) == [1, 2, 3, 4, 5]
        assert merge_sorted_inplace([], [1]) == [1]


def test_palindrome_pointer():
        assert is_palindrome_two_pointer("abba") is True
        assert is_palindrome_two_pointer("abca") is False
        assert is_palindrome_two_pointer("") is True


def test_container():
        assert container_with_most_water([1, 8, 6, 2, 5, 4, 8, 3, 7]) == 49
        assert container_with_most_water([1, 1]) == 1
        assert container_with_most_water([]) == 0
