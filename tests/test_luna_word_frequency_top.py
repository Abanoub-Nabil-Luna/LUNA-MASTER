"""اختبارات luna_word_frequency_top — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_word_frequency_top import (
    rarest_word,
    top_words,
    unique_word_count,
    word_count_total,
    word_frequencies,
    words_above,
)


def test_frequencies():
    freqs = word_frequencies("a b a")
    assert freqs == {"a": 2, "b": 1}


def test_casefold():
    freqs = word_frequencies("The the THE")
    assert freqs == {"the": 3}
    raw = word_frequencies("The the", lowercase=False)
    assert raw == {"The": 1, "the": 1}


def test_top():
    assert top_words("b a b a c", 2) == [("a", 2), ("b", 2)]
    try:
        top_words("x", -1)
        assert False
    except ValueError:
        pass


def test_counts():
    assert word_count_total("a b c") == 3
    assert unique_word_count("a b a") == 2
    assert word_count_total("") == 0


def test_rarest():
    assert rarest_word("a a b c") == "b"
    assert rarest_word("") is None


def test_above():
    assert words_above("a b a b c", 1) == ["a", "b"]
    try:
        words_above("x", 0)
        assert False
    except ValueError:
        pass
