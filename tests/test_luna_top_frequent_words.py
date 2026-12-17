"""اختبارات luna_top_frequent_words — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_top_frequent_words import (
    frequency_rank,
    frequent_words_min_count,
    rarest_word,
    top_frequent_words,
    word_frequencies,
)


def test_top():
    words = ["i", "love", "leetcode", "i", "love", "coding"]
    assert top_frequent_words(words, 2) == ["i", "love"]
    assert top_frequent_words(words, 4) == ["i", "love", "coding", "leetcode"]
    assert top_frequent_words([], 3) == []
    assert top_frequent_words(["a"], 0) == []


def test_top_tie():
    assert top_frequent_words(["the", "day", "is", "sunny", "the", "the", "the", "sunny", "is", "is"], 4) == [
        "the", "is", "sunny", "day",
    ]


def test_frequencies():
    freqs = word_frequencies("a b a")
    assert freqs["a"] == 2 and freqs["b"] == 1
    assert word_frequencies("") == {}


def test_min_count():
    words = ["a", "a", "b", "c"]
    assert frequent_words_min_count(words, 2) == ["a"]
    assert frequent_words_min_count(words, 1) == ["a", "b", "c"]


def test_rarest():
    assert rarest_word(["a", "a", "b", "c"]) == "b"
    assert rarest_word([]) is None


def test_rank():
    words = ["a", "a", "b"]
    assert frequency_rank(words, "a") == 1
    assert frequency_rank(words, "b") == 2
    assert frequency_rank(words, "z") is None
