"""اختبارات luna_palindrome_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_palindrome_check import (
    count_palindromic_substrings,
    is_number_palindrome,
    is_palindrome,
    is_palindrome_strict,
    longest_palindrome_substring,
    mirror_word,
    near_palindrome,
    normalize_text,
    palindrome_partitions_min,
)


def test_normalize():
    assert normalize_text("A man, a plan!") == "amanaplan"
    assert normalize_text("مُحَمَّد") == "محمد"


def test_is_palindrome_true():
    assert is_palindrome("level") is True
    assert is_palindrome("A man, a plan, a canal: Panama") is True
    assert is_palindrome("سلام") is True


def test_is_palindrome_false():
    assert is_palindrome("hello") is False
    assert is_palindrome("") is False
    assert is_palindrome("!!!") is False


def test_is_palindrome_strict():
    assert is_palindrome_strict("abba") is True
    assert is_palindrome_strict("A man") is False
    assert is_palindrome_strict("") is False


def test_number_palindrome():
    assert is_number_palindrome(12321) is True
    assert is_number_palindrome(123) is False


def test_longest_palindrome_substring():
    assert longest_palindrome_substring("babad") in ("bab", "aba")
    assert longest_palindrome_substring("cbbd") == "bb"
    assert longest_palindrome_substring("abc") == "a"
    assert longest_palindrome_substring("") == ""


def test_partitions_min():
    assert palindrome_partitions_min("aab") == 1
    assert palindrome_partitions_min("abba") == 0


def test_count_palindromic_substrings():
    assert count_palindromic_substrings("aaa") >= 3
    assert count_palindromic_substrings("ab", min_length=2) == 0


def test_near_palindrome():
    assert near_palindrome("racecar") is True
    assert near_palindrome("racecaw") is True
    assert near_palindrome("abcdef") is False


def test_near_palindrome_two_edits():
    assert near_palindrome("abcd", max_edits=2) is True


def test_mirror_word():
    out = mirror_word("wow")
    assert out["palindrome"] is True
    assert out["reversed"] == "wow"
    out2 = mirror_word("cat")
    assert out2["palindrome"] is False
    assert out2["reversed"] == "tac"
