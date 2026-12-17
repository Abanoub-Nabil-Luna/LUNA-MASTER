"""اختبارات luna_char_frequency — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_char_frequency import (
    arabic_letter_counts,
    char_counts,
    frequency_percent,
    longest_words,
    letter_counts,
    readability_hint,
    sentence_count,
    strip_diacritics,
    top_items,
    unique_chars,
    word_counts,
)


def test_char_counts_case():
    assert char_counts("Aa")["a"] == 2
    assert char_counts("Aa", case_sensitive=True)["A"] == 1


def test_char_counts_ignore_spaces():
    assert char_counts("a b") == {"a": 1, "b": 1}
    assert char_counts("a b", ignore_spaces=False)[" "] == 1


def test_letter_counts():
    out = letter_counts("a1!b")
    assert out == {"a": 1, "b": 1}


def test_strip_diacritics():
    assert strip_diacritics("مُحَمَّد") == "محمد"
    assert strip_diacritics("بلا") == "بلا"


def test_arabic_letter_counts():
    out = arabic_letter_counts("سلامٌ عليكم")
    assert out["س"] == 1
    assert " " not in out
    assert "a" not in out


def test_word_counts():
    out = word_counts("كتاب كتاب قلم")
    assert out == {"كتاب": 2, "قلم": 1}


def test_word_counts_min_length():
    out = word_counts("في من اللغة", min_length=3)
    assert out == {"اللغة": 1}


def test_top_items():
    out = top_items({"b": 2, "a": 2, "c": 1}, limit=2)
    assert out == [("a", 2), ("b", 2)]


def test_top_items_limit_zero():
    assert top_items({"a": 1}, limit=0) == []


def test_frequency_percent():
    out = frequency_percent({"a": 3, "b": 1})
    assert out["a"] == 75.0
    assert out["b"] == 25.0


def test_frequency_percent_empty():
    try:
        frequency_percent({})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unique_chars():
    assert unique_chars("banana") == ["b", "a", "n"]
    assert unique_chars("") == []


def test_longest_words():
    out = longest_words("قلم كتابات مصباح قلم", limit=2)
    assert out[0] == "كتابات"
    assert "قلم" in out


def test_sentence_count():
    assert sentence_count("أول. ثانٍ؟ ثالث!") == 3
    assert sentence_count("") == 0
    assert sentence_count("بلا نهاية") == 1


def test_readability_hint():
    out = readability_hint("كلمة طويلة")
    assert out == 5.0


def test_readability_hint_empty():
    try:
        readability_hint("   ")
        assert False, "expected ValueError"
    except ValueError:
        pass
