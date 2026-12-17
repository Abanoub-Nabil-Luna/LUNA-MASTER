"""اختبارات luna_anagram_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_anagram_check import (
    anagram_pairs,
    anagram_signature,
    is_anagram,
    is_anagram_counts,
    min_removals_to_anagram,
    normalize_word,
)


def test_normalize():
    assert normalize_word("Hello!") == "hello"
    assert normalize_word("A B C") == "abc"
    assert normalize_word("") == ""


def test_anagram():
    assert is_anagram("listen", "silent") is True
    assert is_anagram("Listen", "Silent") is True
    assert is_anagram("hello", "world") is False
    assert is_anagram("abc", "abcd") is False


def test_counts_agree():
    samples = [("listen", "silent"), ("aabb", "baba"), ("x", "y"), ("", "")]
    for left, right in samples:
        assert is_anagram(left, right) == is_anagram_counts(left, right)


def test_signature():
    assert anagram_signature("Listen") == "eilnst"
    assert anagram_signature("!!") == ""


def test_pairs():
    words = ["listen", "silent", "enlist", "hello"]
    assert anagram_pairs(words) == 3
    assert anagram_pairs([]) == 0


def test_removals():
    assert min_removals_to_anagram("cde", "abc") == 4
    assert min_removals_to_anagram("abc", "abc") == 0
    assert min_removals_to_anagram("", "abc") == 3
