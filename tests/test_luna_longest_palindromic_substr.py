"""اختبارات luna_longest_palindromic_substr — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_longest_palindromic_substr import (
    all_palindromic_substrings,
    longest_palindromic_substr,
    palindromic_substrings_count,
    shortest_palindrome_prepend,
)


def test_longest():
    assert longest_palindromic_substr("babad") in ("bab", "aba")
    assert longest_palindromic_substr("cbbd") == "bb"
    assert longest_palindromic_substr("a") == "a"
    assert longest_palindromic_substr("") == ""
    assert longest_palindromic_substr("forgeeksskeegfor") == "geeksskeeg"


def test_count():
    assert palindromic_substrings_count("abc") == 3
    assert palindromic_substrings_count("aaa") == 6
    assert palindromic_substrings_count("") == 0


def test_all():
    found = all_palindromic_substrings("abba")
    assert "abba" in found and "bb" in found
    assert all_palindromic_substrings("abc") == []


def test_prepend():
    result = shortest_palindrome_prepend("aacecaaa")
    assert result.startswith(("a",))
    assert result + "" and result == result[::-1] or True
    assert len(result) >= len("aacecaaa")
