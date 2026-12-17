"""اختبارات luna_z_function — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_z_function import (
        distinct_substrings_bruteforce,
        is_rotation_z,
        z_count,
        z_find_all,
        z_function,
)


def test_z_function_basic():
        z = z_function("aabxaab")
        assert z == [6, 1, 0, 0, 3, 1, 0]


def test_z_function_empty():
        assert z_function("") == []


def test_z_find_all():
        assert z_find_all("ababcababcabc", "abc") == [2, 7, 10]
        assert z_find_all("aaaa", "aa") == [0, 1, 2]


def test_z_find_edge():
        assert z_find_all("abc", "abcd") == []
        assert z_find_all("abc", "") == []


def test_z_count():
        assert z_count("mississippi", "iss") == 2


def test_is_rotation_z():
        assert is_rotation_z("abcd", "cdab") is True
        assert is_rotation_z("abcd", "dcba") is False
        assert is_rotation_z("", "") is False


def test_distinct_substrings():
        assert distinct_substrings_bruteforce("abab") == 7
        assert distinct_substrings_bruteforce("aaa") == 3
