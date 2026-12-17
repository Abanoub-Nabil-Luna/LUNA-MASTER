"""اختبارات luna_ngram — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ngram import (
    all_ngrams,
    char_ngrams,
    distinct_n_ratio,
    ngram_counts,
    overlap,
    similarity_text,
    skip_bigrams,
    top_ngrams,
    word_ngrams,
)


def test_word_bigrams():
    grams = word_ngrams("في البيت الجديد".split(), 2)
    assert grams == [("في", "البيت"), ("البيت", "الجديد")]


def test_word_unigrams():
    assert word_ngrams(["أ", "ب"], 1) == [("أ",), ("ب",)]


def test_word_ngrams_short_input():
    assert word_ngrams(["واحد"], 2) == []


def test_word_ngrams_invalid_n():
    try:
        word_ngrams(["أ"], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_char_ngrams():
    assert char_ngrams("abcd", 2) == ["ab", "bc", "cd"]


def test_char_ngrams_padding():
    grams = char_ngrams("ab", 3, pad=True)
    assert grams[0] == "  a"
    assert grams[-1] == "b  "


def test_all_ngrams_range():
    grams = all_ngrams(["أ", "ب", "ج"], 1, 2)
    assert ("أ",) in grams
    assert ("أ", "ب") in grams
    assert len(grams) == 3 + 2


def test_ngram_counts():
    counts = ngram_counts([("أ", "ب"), ("أ", "ب"), ("ب", "ج")])
    assert counts["أ ب"] == 2
    assert counts["ب ج"] == 1


def test_top_ngrams_with_stopwords():
    tokens = "في البيت في الحديقة في البيت".split()
    top = top_ngrams(tokens, n=2, limit=2, stopwords=["في"])
    assert top[0][0] == "البيت الحديقة" or top[0][0] == "البيت في"
    assert all("في" not in g or g == "البيت في" for g, _c in top)


def test_overlap_jaccard():
    assert overlap([("أ",), ("ب",)], [("أ",), ("ب",)]) == 1.0
    assert overlap([("أ",)], [("ب",)]) == 0.0
    assert overlap([], []) == 1.0


def test_similarity_text():
    assert similarity_text("في البيت الكبير", "في البيت الكبير", n=2) == 1.0
    score = similarity_text("في البيت الكبير", "في السيارة السريعة", n=1)
    assert 0.0 < score < 1.0


def test_skip_bigrams():
    grams = skip_bigrams(["أ", "ب", "ج"], skip=1)
    assert ("أ", "ب") in grams
    assert ("أ", "ج") in grams
    assert ("ب", "ج") in grams
    assert len(grams) == 3


def test_distinct_n_ratio():
    assert distinct_n_ratio(["أ", "ب", "أ", "ب"], 1) == 0.5
    assert distinct_n_ratio(["أ", "ب", "ج"], 2) == 1.0
    assert distinct_n_ratio([], 2) == 0.0
