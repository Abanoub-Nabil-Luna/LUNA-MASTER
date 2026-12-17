"""اختبارات luna_word_break — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_word_break import (
    longest_dict_word,
    min_words_split,
    word_break,
    word_break_all,
)


def test_word_break():
    words = {"leet", "code"}
    assert word_break("leetcode", words) is True
    assert word_break("leetscode", words) is False
    assert word_break("", words) is True


def test_break_all():
    splits = word_break_all("catsanddog", {"cat", "cats", "and", "sand", "dog"})
    assert "cat sand dog" in splits
    assert "cats and dog" in splits
    assert len(splits) == 2


def test_min_words():
    words = {"a", "aa", "aaa"}
    assert min_words_split("aaa", words) == 1
    assert min_words_split("aaaa", words) == 2
    assert min_words_split("b", words) == -1


def test_longest_prefix():
    words = {"app", "apple", "ap"}
    assert longest_dict_word("application", words) == "app"
    assert longest_dict_word("banana", words) is None


def test_empty_text():
    assert word_break_all("", {"a"}) == [""]
