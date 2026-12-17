"""اختبارات luna_number_words — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_number_words import (
    number_to_words,
    ordinal_english,
    three_digits_to_words,
    words_to_number_ones_only,
)


def test_three_digits():
    assert three_digits_to_words(0) == ""
    assert three_digits_to_words(5) == "five"
    assert three_digits_to_words(21) == "twenty-one"
    assert three_digits_to_words(305) == "three hundred five"


def test_three_digits_range():
    try:
        three_digits_to_words(1000)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_number_to_words_basic():
    assert number_to_words(0) == "zero"
    assert number_to_words(7) == "seven"
    assert number_to_words(42) == "forty-two"


def test_number_to_words_scales():
    assert number_to_words(1000) == "one thousand"
    assert number_to_words(1234567) == "one million two hundred thirty-four thousand five hundred sixty-seven"


def test_number_to_words_negative():
    assert number_to_words(-3) == "minus three"


def test_words_ones_only():
    assert words_to_number_ones_only("seven") == 7
    assert words_to_number_ones_only("twelve") == 12


def test_words_unknown():
    try:
        words_to_number_ones_only("gazillion")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ordinal():
    assert ordinal_english(1) == "one st".replace(" ", "")
    assert ordinal_english(21) == "twenty-first"
    assert ordinal_english(11) == "eleventh"
