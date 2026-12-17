"""اختبارات luna_word_break — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_word_break import (
    max_coverage,
    min_words_split,
    word_break,
    word_break_all,
)


def test_word_break():
    assert word_break("leetcode", ["leet", "code"]) is True
    assert word_break("applepenapple", ["apple", "pen"]) is True
    assert word_break("catsandog", ["cats", "dog", "sand", "and", "cat"]) is False
    assert word_break("", ["a"]) is True
    assert word_break("a", []) is False


def test_all():
    splits = word_break_all("catsanddog", ["cat", "cats", "and", "sand", "dog"])
    assert sorted(splits) == ["cat sand dog", "cats and dog"]
    assert word_break_all("abc", ["x"]) == []


def test_min_words():
    assert min_words_split("leetcode", ["leet", "code"]) == 2
    assert min_words_split("aaa", ["a", "aa"]) == 2
    assert min_words_split("abc", ["a", "b"]) == -1


def test_coverage():
    assert max_coverage("leetcode", ["leet", "code"]) == 8
    assert max_coverage("leetx", ["leet"]) == 4
    assert max_coverage("abc", ["z"]) == 0
