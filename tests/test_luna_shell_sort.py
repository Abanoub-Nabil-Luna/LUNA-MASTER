"""اختبارات luna_shell_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_shell_sort import (
        gap_sequence_knuth,
        gap_sequence_shell,
        shell_sort,
        shell_sort_simple,
)


def test_shell_sort_basic():
        assert shell_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
        assert shell_sort([]) == []
        assert shell_sort([3]) == [3]


def test_shell_sort_key():
        words = ["ccc", "a", "bb"]
        assert shell_sort(words, key=len) == ["a", "bb", "ccc"]


def test_shell_sort_reverse():
        assert shell_sort([1, 3, 2], reverse=True) == [3, 2, 1]


def test_shell_sort_simple():
        assert shell_sort_simple([9, 8, 3, 7, 5, 6, 4, 1]) == [1, 3, 4, 5, 6, 7, 8, 9]


def test_gap_sequences():
        assert gap_sequence_knuth(20) == [13, 4, 1]
        assert gap_sequence_shell(20) == [10, 5, 2, 1]
        assert gap_sequence_knuth(1) == []
