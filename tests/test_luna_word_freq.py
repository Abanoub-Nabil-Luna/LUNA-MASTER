"""اختبارات luna_word_freq — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_word_freq import (
    coverage,
    distinct_count,
    frequency_of,
    freq_table,
    rare_words,
    tokenize,
    top_words,
    word_freq,
)


def test_tokenize():
    assert tokenize("Hello, world!") == ["Hello", "world"]


def test_word_freq():
    freq = word_freq("a b a A")
    assert freq == {"a": 3, "b": 1}


def test_word_freq_case_sensitive():
    freq = word_freq("a A", lower=False)
    assert freq == {"a": 1, "A": 1}


def test_top_words():
    top = top_words("قطة كلب قطة حمار", 2)
    assert top[0] == ("قطة", 2)


def test_top_words_stopwords():
    top = top_words("في البيت في الحديقة", 5)
    assert ("في", 2) not in top


def test_frequency_of():
    assert frequency_of("x y x", "x") == 2
    assert frequency_of("x y", "z") == 0


def test_rare_words():
    assert rare_words("a b b c") == ["a", "c"]


def test_coverage():
    assert coverage("a a b", 1) == 2 / 3
    assert coverage("", 3) == 0.0


def test_distinct_count():
    assert distinct_count("a b a c") == 3


def test_freq_table_lines():
    table = freq_table("b a b")
    lines = table.splitlines()
    assert len(lines) == 2
    assert lines[0].strip().startswith("b")
