# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لتطبيع العربية (شبكة معطلة)."""
import pytest

from modules.core.loky_link_arabic_normalize import (
    normalize, normalize_query, strip_tashkeel, unify_digits,
    unify_letters, highlight_ranges,
)


def test_strip_tashkeel_and_tatweel():
    assert strip_tashkeel("مُحَمَّدـ") == "محمد"
    assert strip_tashkeel("كِتَاب") == "كتاب"


def test_unify_hamza_and_taa_and_alef():
    assert unify_letters("أحمد إسلام آية") == "احمد اسلام ايه"
    assert unify_letters("مدرسة") == "مدرسه"
    assert unify_letters("على") == "علي"
    assert unify_letters("سؤال مؤمن") == "سوال مومن"


def test_unify_digits_arabic_indic():
    assert unify_digits("١٢٣٤٥") == "12345"
    assert unify_digits("۰۶۷") == "067"
    assert unify_digits("abc123") == "abc123"


def test_normalize_full_pipeline():
    assert normalize("مُحَمَّد أَحْمَد ١٢٣") == "محمد احمد 123"
    assert normalize("  فضاءات    متعددة  ") == "فضاءات متعددة"


def test_normalize_query_drops_waw():
    assert normalize_query("محمد و أحمد") == "محمد احمد"
    assert normalize_query("ورد") == "ورد"


def test_highlight_ranges_overlap_safe():
    assert highlight_ranges("اب ابا اب", "اب") == [[0, 2], [3, 5], [6, 8]]
    assert highlight_ranges("اي حاجة", "موجود") == []
    assert highlight_ranges("", "اب") == []


def test_non_string_rejected():
    with pytest.raises(TypeError):
        normalize(123)
