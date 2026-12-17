"""اختبارات luna_rolling_hash — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rolling_hash import (
    find_pattern_rolling,
    has_duplicate_substring,
    longest_repeated_rolling,
    polynomial_hash,
    rolling_hashes,
)


def test_hash():
    assert polynomial_hash("") == 0
    assert polynomial_hash("a") == ord("a")
    assert polynomial_hash("ab") == ord("a") * 256 + ord("b")


def test_rolling():
    hashes = rolling_hashes("abcd", 2)
    assert len(hashes) == 3
    assert hashes[0] == polynomial_hash("ab")
    assert hashes[1] == polynomial_hash("bc")
    assert rolling_hashes("ab", 5) == []


def test_pattern():
    assert find_pattern_rolling("ababc", "ab") == [0, 2]
    assert find_pattern_rolling("aaaa", "aa") == [0, 1, 2]
    assert find_pattern_rolling("abc", "zz") == []
    assert find_pattern_rolling("abc", "") == [0, 1, 2, 3]


def test_duplicate():
    assert has_duplicate_substring("banana", 3) is True
    assert has_duplicate_substring("abcd", 2) is False
    assert has_duplicate_substring("aaaa", 2) is True
    assert has_duplicate_substring("abc", 0) is False


def test_longest_repeated():
    assert longest_repeated_rolling("banana") == "ana"
    assert longest_repeated_rolling("abcd") == ""
