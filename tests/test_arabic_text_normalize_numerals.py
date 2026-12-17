"""Tests for modules.knowledge.arabic_text (normalize + numerals)."""

import pytest

from modules.knowledge.arabic_text.normalize import (
    ArabicNormalizer,
    DEFAULT_PROFILE,
    NormalizationProfile,
    normalize,
    normalize_light,
    strip_diacritics,
    strip_tatweel,
    fold_alef,
    fold_taa_marbuta,
    fold_yaa,
    collapse_whitespace,
    to_western_digits,
)
from modules.knowledge.arabic_text.numerals import (
    digits_to_int,
    has_digits,
    parse_number_words,
    words_to_int,
)


# ---------------- normalize ----------------

def test_strip_diacritics_removes_tashkeel_only():
    marked = "مُحَمَّد"
    assert strip_diacritics(marked) == "محمد"
    assert strip_diacritics("سلام") == "سلام"


def test_strip_tatweel_removes_elongation():
    assert strip_tatweel("مرحــــبا") == "مرحبا"


def test_fold_alef_unifies_variants():
    assert fold_alef("أإآٱا") == "ا" * 5


def test_fold_yaa_and_taa():
    assert fold_yaa("على") == "علي"
    assert fold_taa_marbuta("شجرة") == "شجره"


def test_normalize_folds_equivalent_spellings():
    assert normalize("مُحَمَّد") == normalize("محمد")
    assert normalize("شَجَرَة") == normalize("شجره")
    assert normalize("على الطاولة") == normalize("علي الطاوله")


def test_normalize_converts_arabic_indic_digits():
    assert normalize("سنة ٢٠٢٤") == "سنه 2024"


def test_normalize_keeps_default_punctuation():
    assert "،" in normalize("مرحبا، العالم")


def test_normalize_drop_punct_profile():
    profile = NormalizationProfile(drop_punct=True)
    assert normalize("مرحبا، العالم!", profile) == "مرحبا العالم"


def test_normalize_light_preserves_spelling():
    assert normalize_light("مُحَمَّــد ٥") == "مُحَمَّد 5"
    assert normalize_light("على") == "على"  # no folding in light mode


def test_collapse_whitespace_trims_and_squeezes():
    assert collapse_whitespace("  a   b\t c \n") == "a b c"


def test_empty_input_returns_empty():
    assert normalize("") == ""
    assert normalize(None or "") == ""


def test_normalizer_caches_repeats():
    n = ArabicNormalizer()
    first = n.normalize("مُحَمَّد")
    second = n.normalize("مُحَمَّد")
    assert first == second
    assert n.cache


# ---------------- numerals ----------------

def test_to_western_digits_all_variants():
    assert to_western_digits("٠١٢٣٤٥٦٧٨٩") == "0123456789"
    assert to_western_digits("۲۰۲۴") == "2024"


def test_digits_to_int_extracts_first_run():
    assert digits_to_int("عندى 25 جنيه") == 25
    assert digits_to_int("سنة ٢٠٢٤م") == 2024
    assert digits_to_int("لا يوجد", default=7) == 7


def test_has_digits():
    assert has_digits("٥ تفاحات")
    assert not has_digits("بدون ارقام")


def test_words_to_int_simple_and_compound():
    assert words_to_int("خمسة") == 5
    assert words_to_int("عشرين") == 20
    assert words_to_int("خمسة وعشرين") == 25
    assert words_to_int("مية وعشرين") == 120
    assert words_to_int("الف وخمسمية") == 1500


def test_words_to_int_requires_normalized_text():
    # Unfolded alef variant still matches because the table stores folded keys
    # only for entries that need folding; ألف is stored explicitly too.
    assert words_to_int("ألف") == 1000
    assert words_to_int("كلام عادي", default=None) is None


def test_parse_number_words_prefers_digits():
    assert parse_number_words("عندى 5 سنين") == 5
    assert parse_number_words("خمسة") == 5
    assert parse_number_words("ولا حاجة", default=-1) == -1


@pytest.mark.parametrize(
    "word,value",
    [("صفر", 0), ("واحد", 1), ("اتنين", 2), ("تلاتة", 3), ("عشرة", 10)],
)
def test_common_number_words(word, value):
    assert words_to_int(word) == value


def test_words_to_int_ignores_unknown_pieces():
    assert words_to_int("خمسة سواك") == 5
    assert words_to_int("سواك خمسة") == 5
