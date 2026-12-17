"""اختبارات luna_arabic_normalize — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_arabic_normalize import (
    arabic_ratio,
    collapse_spaces,
    dedupe_variants,
    full_normalize,
    is_arabic,
    light_normalize,
    normalize_alef,
    normalize_hamza,
    normalize_ta_marbuta,
    normalize_ya,
    strip_diacritics,
    strip_tatweel,
    token_eq,
)


def test_strip_diacritics():
    assert strip_diacritics("مُحَمَّد") == "محمد"
    assert strip_diacritics("الْقَرْآنُ الكَرِيم") == "القرآن الكريم"


def test_strip_tatweel():
    assert strip_tatweel("مــدرســة") == "مدرسة"


def test_normalize_alef():
    assert normalize_alef("أحمد إبراهيم آل ثاني") == "احمد ابراهيم ال ثاني"
    assert normalize_alef("ٱلله") == "الله"


def test_normalize_ya_and_ta():
    assert normalize_ya("على") == "علي"
    assert normalize_ta_marbuta("مدرسة") == "مدرسه"


def test_normalize_hamza():
    assert normalize_hamza("سؤال") == "سوال"
    assert normalize_hamza("مؤمن") == "مومن"
    assert normalize_hamza("مسئولة") == "مسئوله".replace("ئ", "ي")


def test_light_vs_full():
    assert light_normalize("مدرسة") == "مدرسة"
    assert full_normalize("مدرسة") == "مدرسه"


def test_full_normalize_variants_equal():
    assert full_normalize("أحمد") == full_normalize("احمد")
    assert full_normalize("إسلام") == full_normalize("اسلام")
    assert full_normalize("مدرسة") == full_normalize("مدرسه")
    assert full_normalize("علي") == full_normalize("على")


def test_collapse_spaces():
    assert collapse_spaces("  نص   متعدد   المسافات  ") == "نص متعدد المسافات"


def test_is_arabic():
    assert is_arabic("مرحبا بالعالم") is True
    assert is_arabic("hello world") is False
    assert is_arabic("") is False
    assert is_arabic("مرحبا hello") is False


def test_arabic_ratio():
    assert arabic_ratio("مرحبا") == 1.0
    assert arabic_ratio("abc") == 0.0
    assert arabic_ratio("") == 0.0
    mixed = arabic_ratio("مرحبا abc")
    assert 0.4 < mixed < 0.6


def test_token_eq():
    assert token_eq("أحمد", "احمد") is True
    assert token_eq("مدرسة", "مدرسه") is True
    assert token_eq("كتاب", "قلم") is False


def test_dedupe_variants():
    words = ["أحمد", "احمد", "محمد", "محمّد"]
    deduped = dedupe_variants(words)
    assert len(deduped) == 2
    assert deduped[0] == "أحمد"
    assert deduped[1] == "محمد"
