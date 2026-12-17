"""اختبارات luna_anagram — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_anagram import (
    anagram_key,
    anagram_substring,
    difference_letters,
    group_anagrams,
    is_anagram,
    letter_profile,
    strip_marks,
)


def test_strip_marks():
    assert strip_marks("مُحَمَّد") == "محمد"


def test_is_anagram_true():
    assert is_anagram("listen", "silent") is True
    assert is_anagram("مرحبا", "ابهرم") is True


def test_is_anagram_false():
    assert is_anagram("hello", "world") is False
    assert is_anagram("aab", "abb") is False


def test_anagram_case_and_marks():
    assert is_anagram("LIsTen", "SILENT") is True
    assert is_anagram("مُحمد", "محمد") is True


def test_letter_profile():
    assert letter_profile("a!b a") == {"a": 2, "b": 1}


def test_anagram_key():
    assert anagram_key("Listen") == "eilnst"


def test_group_anagrams():
    groups = group_anagrams(["eat", "tea", "tan", "ate", "nat"])
    joined = sorted("".join(g) for g in groups)
    assert "eatteaate" in joined
    assert len(groups) == 2


def test_anagram_substring():
    assert anagram_substring("cbaebabacd", "abc") == [0, 6]
    assert anagram_substring("abab", "ab") == [0, 1, 2]


def test_anagram_substring_empty():
    assert anagram_substring("", "a") == []
    assert anagram_substring("abc", "") == []


def test_difference_letters():
    extra_a, extra_b = difference_letters("abc", "abx")
    assert extra_a == {"c": 1}
    assert extra_b == {"x": 1}
