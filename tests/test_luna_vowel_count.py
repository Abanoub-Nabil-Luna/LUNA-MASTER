"""اختبارات luna_vowel_count — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vowel_count import (
    count_consonants,
    count_harakat,
    count_shadda,
    count_tanween,
    count_vowels,
    has_tashkeel,
    is_vowel,
    longest_vowel_run,
    syllable_estimate_latin,
    vowel_positions,
    vowel_ratio,
)


def test_is_vowel():
    assert is_vowel("a") is True
    assert is_vowel("ا") is True
    assert is_vowel("و") is True
    assert is_vowel("ب") is False
    assert is_vowel("z") is False


def test_count_vowels():
    assert count_vowels("hello") == 2
    assert count_vowels("سلام") == 2
    assert count_vowels("") == 0
    assert count_vowels("xyz") == 0


def test_count_consonants():
    assert count_consonants("hello") == 3
    assert count_consonants("بسم") == 2
    assert count_consonants("a1!") == 0


def test_vowel_ratio():
    assert vowel_ratio("ae") == 1.0
    assert vowel_ratio("bc") == 0.0
    assert vowel_ratio("") == 0.0
    assert vowel_ratio("ab") == 0.5


def test_count_harakat():
    assert count_harakat("مُحَمَّد") == 2
    assert count_harakat("محمد") == 0


def test_count_tanween():
    assert count_tanween("كتابٌ") == 1
    assert count_tanween("كتاب") == 0


def test_count_shadda():
    assert count_shadda("مُحَمَّد") == 1
    assert count_shadda("محمد") == 0


def test_has_tashkeel():
    assert has_tashkeel("مُحَمَّد") is True
    assert has_tashkeel("محمد") is False


def test_syllable_estimate():
    assert syllable_estimate_latin("hello") == 2
    assert syllable_estimate_latin("cake") == 1
    assert syllable_estimate_latin("a") == 1
    assert syllable_estimate_latin("") == 0


def test_vowel_positions():
    assert vowel_positions("hello") == [1, 4]
    assert vowel_positions("bcd") == []


def test_longest_vowel_run():
    assert longest_vowel_run("seafood") == 3
    assert longest_vowel_run("bcdf") == 0
