"""اختبارات luna_kmp_search — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_kmp_search import (
        failure_function,
        kmp_count,
        kmp_find_all,
        kmp_first,
        longest_prefix_suffix,
        periodicity,
)


def test_failure_function():
        assert failure_function("ababaca") == [0, 0, 1, 2, 3, 0, 1]
        assert failure_function("aaaa") == [0, 1, 2, 3]


def test_failure_empty():
        try:
                failure_function("")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_find_all():
        assert kmp_find_all("ababcababcabc", "abc") == [2, 7, 10]
        assert kmp_find_all("aaaa", "aa") == [0, 1, 2]


def test_find_all_overlap_and_none():
        assert kmp_find_all("hello", "xyz") == []
        assert kmp_find_all("", "a") == []
        assert kmp_find_all("abc", "") == []


def test_count():
        assert kmp_count("abababab", "ab") == 4
        assert kmp_count("mississippi", "iss") == 2


def test_first():
        assert kmp_first("hello world", "world") == 6
        assert kmp_first("abc", "z") == -1


def test_periodicity():
        assert periodicity("abcabcabc") == "abc"
        assert periodicity("abcdef") is None


def test_longest_prefix_suffix():
        assert longest_prefix_suffix("abab") == 2
        assert longest_prefix_suffix("abcd") == 0
