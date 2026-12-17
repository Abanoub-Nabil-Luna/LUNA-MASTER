"""اختبارات luna_char_histogram — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_char_histogram import (
    are_anagram_chars,
    char_histogram,
    is_isogram,
    letter_only_histogram,
    most_common_char,
)


def test_histogram():
    assert char_histogram("aab") == {"a": 2, "b": 1}
    assert char_histogram("a b", skip_spaces=True) == {"a": 1, "b": 1}
    assert char_histogram("a b", skip_spaces=False) == {"a": 1, " ": 1, "b": 1}


def test_most_common():
    assert most_common_char("abbb") == "b"
    assert most_common_char("ab") == "a"
    assert most_common_char("") is None


def test_isogram():
    assert is_isogram("abc") is True
    assert is_isogram("aba") is False
    assert is_isogram("") is True


def test_anagrams():
    assert are_anagram_chars("abc", "cba") is True
    assert are_anagram_chars("abc", "abd") is False


def test_letters_only():
    assert letter_only_histogram("a1!b2") == {"a": 1, "b": 1}
    assert letter_only_histogram("123") == {}
