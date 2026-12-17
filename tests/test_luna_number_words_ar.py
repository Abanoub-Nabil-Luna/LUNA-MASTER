"""اختبارات luna_number_words_ar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_number_words_ar import (
    arabic_numerals_to_digits,
    digits_to_arabic_numerals,
    to_arabic_ordinal,
    to_arabic_words,
    word_count_estimate,
)


def test_zero_and_small():
    assert to_arabic_words(0) == "صفر"
    assert to_arabic_words(1) == "واحد"
    assert to_arabic_words(7) == "سبعة"


def test_teens_and_tens():
    assert to_arabic_words(11) == "أحد عشر"
    assert to_arabic_words(20) == "عشرون"
    assert to_arabic_words(25) == "خمسة وعشرون"
    assert to_arabic_words(99) == "تسعة وتسعون"


def test_hundreds():
    assert to_arabic_words(100) == "مائة"
    assert to_arabic_words(200) == "مائتان"
    assert to_arabic_words(105) == "مائة وخمسة"
    assert to_arabic_words(350) == "ثلاثمائة وخمسون"


def test_thousands():
    assert to_arabic_words(1000) == "ألف"
    assert to_arabic_words(2000) == "ألفان"
    assert to_arabic_words(3000) == "ثلاثة آلاف"
    assert to_arabic_words(25000) == "خمسة وعشرون ألفًا"


def test_millions():
    assert to_arabic_words(1000000) == "مليون"
    assert to_arabic_words(2000000) == "مليونان"
    assert to_arabic_words(5000000) == "خمسة ملايين"
    assert to_arabic_words(20000000) == "عشرون مليونًا"


def test_billions():
    assert to_arabic_words(1000000000) == "مليار"
    assert to_arabic_words(2000000000) == "ملياران"


def test_compound():
    words = to_arabic_words(123456)
    assert "مائة" in words and "ألف" in words and "مائة" in words
    assert "ستة وخمسون" in words


def test_negative():
    assert to_arabic_words(-5) == "سالب خمسة"


def test_ordinal():
    assert to_arabic_ordinal(1) == "الأول"
    assert to_arabic_ordinal(10) == "العاشر"
    assert to_arabic_ordinal(20) == "العشرون"


def test_ordinal_unsupported():
    try:
        to_arabic_ordinal(25)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_eastern_numerals():
    assert digits_to_arabic_numerals(2024) == "٢٠٢٤"


def test_eastern_roundtrip():
    assert arabic_numerals_to_digits("٢٠٢٤") == "2024"
    assert arabic_numerals_to_digits(digits_to_arabic_numerals(987)) == "987"


def test_word_count_estimate():
    assert word_count_estimate(0) == 1
    assert word_count_estimate(25) == 3  # خمسة وعشرون (وع ملتصقة)
