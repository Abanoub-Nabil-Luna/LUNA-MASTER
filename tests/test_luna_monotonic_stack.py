"""اختبارات luna_monotonic_stack — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_monotonic_stack import (
    asteroid_collision,
    remove_adjacent_duplicates,
    remove_k_digits,
    sum_subarray_mins,
    validate_stack_sequence,
)


def test_adjacent_dupes():
    assert remove_adjacent_duplicates("abbaca") == "ca"
    assert remove_adjacent_duplicates("") == ""
    assert remove_adjacent_duplicates("aab") == "b"


def test_remove_k_digits():
    assert remove_k_digits("1432219", 3) == "1219"
    assert remove_k_digits("10200", 1) == "200"
    assert remove_k_digits("10", 2) == "0"


def test_remove_k_errors():
    try:
        remove_k_digits("123", 5)
        assert False
    except ValueError:
        pass


def test_asteroids():
    assert asteroid_collision([5, 10, -5]) == [5, 10]
    assert asteroid_collision([8, -8]) == []
    assert asteroid_collision([-2, -1]) == [-2, -1]
    assert asteroid_collision([10, 2, -5]) == [10]


def test_subarray_mins():
    assert sum_subarray_mins([3, 1, 2]) == 17
    assert sum_subarray_mins([2]) == 2
    assert sum_subarray_mins([]) == 0


def test_stack_sequence():
    assert validate_stack_sequence([1, 2, 3, 4, 5], [4, 5, 3, 2, 1]) is True
    assert validate_stack_sequence([1, 2, 3], [3, 1, 2]) is False
