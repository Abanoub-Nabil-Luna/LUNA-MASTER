"""اختبارات luna_manacher — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_manacher import (
    count_palindromic_substrings,
    is_palindrome,
    longest_palindrome,
    manacher_radii,
)


def test_longest():
    assert longest_palindrome("babad") in ("bab", "aba")
    assert longest_palindrome("cbbd") == "bb"
    assert longest_palindrome("forgeeksskeegfor") == "geeksskeeg"
    assert longest_palindrome("") == ""
    assert longest_palindrome("abc") == "a"


def test_radii_shape():
    radii = manacher_radii("ab")
    assert len(radii) == 2 * 2 + 1
    assert radii[0] == 0
    assert radii[1] == 1


def test_count():
    assert count_palindromic_substrings("abc") == 3
    assert count_palindromic_substrings("aaa") == 6
    assert count_palindromic_substrings("abba") == 4
    assert count_palindromic_substrings("") == 0


def test_is_palindrome():
    assert is_palindrome("abba") is True
    assert is_palindrome("abca") is False
    assert is_palindrome("") is True
