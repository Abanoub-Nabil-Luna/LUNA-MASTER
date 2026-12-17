"""اختبارات luna_ngram_counter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ngram_counter import (
    char_ngrams,
    ngram_frequencies,
    ngram_overlap,
    top_ngrams,
    word_ngrams,
)


def test_word_ngrams():
    grams = word_ngrams("a b c", 2)
    assert grams == [("a", "b"), ("b", "c")]
    assert word_ngrams("a", 2) == []
    assert word_ngrams("a b", 1) == [("a",), ("b",)]


def test_char_ngrams():
    assert char_ngrams("abcd", 2) == [("a", "b"), ("b", "c"), ("c", "d")]
    assert char_ngrams("a b", 2) == [("a", "b")]
    assert char_ngrams("ab", 5) == []


def test_errors():
    try:
        word_ngrams("x", 0)
        assert False
    except ValueError:
        pass
    try:
        char_ngrams("x", 0)
        assert False
    except ValueError:
        pass


def test_frequencies_top():
    grams = word_ngrams("a b a b", 2)
    freqs = ngram_frequencies(grams)
    assert freqs[("a", "b")] == 2
    top = top_ngrams("a b a b", 2, 1)
    assert top == [(("a", "b"), 2)]


def test_overlap():
    assert ngram_overlap("a b c", "a b c", 2) == 1.0
    assert ngram_overlap("a b", "x y", 2) == 0.0
    assert ngram_overlap("", "", 2) == 0.0
