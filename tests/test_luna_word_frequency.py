"""اختبارات محلّل التكرار: تطبيع، كلمات توقف، تعادل حتمي، وعرض."""

import pytest

from modules.core.luna_word_frequency import (
    FrequencyError,
    analyze,
    coverage,
    normalize_word,
    render_top,
)


# -- التطبيع ------------------------------------------------------------------

def test_normalize_word_rules():
    assert normalize_word("مُحَمَّـد") == "محمد"
    assert normalize_word("مدرسة") == "مدرسه"
    assert normalize_word("على") == "علي"
    assert normalize_word("أحمد") == "احمد"
    with pytest.raises(FrequencyError):
        normalize_word(5)  # type: ignore[arg-type]


# -- التحليل ------------------------------------------------------------------

def test_analyze_counts_across_texts_and_skips_short():
    report = analyze(["شبكة شبكة بيت", "شبكة واسعة"], top=5)
    assert report.top[0] == ("شبكة", 3) or (report.top[0].word, report.top[0].count) == ("شبكة", 3)
    words = [item.word for item in report.top]
    assert "بيت" in words and "واسعة" in words
    assert all(len(item.word) >= 2 for item in report.top)
    assert report.total_words == 6   # كل الكلمات بعدها التطبيع عدا أحادية؟ لا: العد قبل فلترة الطول
    # ملاحظة: العد يجري بعد فلترة الطول، فأعيد الحساب: شبكة×3 بيت واسعة = 5 كلمات ≥2.
    assert report.total_words == 5


def test_stopwords_removed_after_normalization():
    report = analyze(["في البيت وفي الشارع"], stopwords=("في",), top=10)
    words = [item.word for item in report.top]
    assert "في" not in words
    assert "بيت" in words and "شارع" in words


def test_ties_break_alphabetically_deterministic():
    report = analyze(["باب ألف", "ألف باب"], top=10)
    assert [item.word for item in report.top] == ["ألف", "باب"]  # تعادل تكرار → أبجديًا
    again = analyze(["باب ألف", "ألف باب"], top=10)
    assert [item.word for item in again.top] == [item.word for item in report.top]


def test_analyze_validation_codes():
    with pytest.raises(FrequencyError) as wrong_type:
        analyze("نص")  # type: ignore[arg-type]
    assert wrong_type.value.code == "texts_invalid"
    with pytest.raises(FrequencyError) as bad_top:
        analyze(["نص"], top=0)
    assert bad_top.value.code == "top_invalid"
    with pytest.raises(FrequencyError) as bad_stop:
        analyze(["نص"], stopwords=(5,))
    assert bad_stop.value.code == "stopword_invalid"
    with pytest.raises(FrequencyError) as empty_items:
        analyze(["نص"], stopwords=None)  # type: ignore[arg-type]
    assert empty_items.value.code == "stopword_invalid"


# -- التغطية والعرض -----------------------------------------------------------

def test_coverage_reduced_fraction():
    report = analyze(["شبكة شبكة بيت"], top=1)
    assert coverage(report) == (2, 3)
    empty = analyze([], top=5)
    assert coverage(empty) == (0, 1)


def test_render_top_deterministic_arabic():
    report = analyze(["شبكة شبكة بيت"], top=2)
    once = render_top(report)
    assert once == render_top(report)
    assert once.startswith("أعلى الكلمات — قائمة: 2 | إجمالي: 3 | فريد: 2 | حصة: 2/3")
    assert "١. شبكة (٢)" in once
    latin = render_top(report, arabic_digits=False)
    assert "1. شبكة (2)" in latin
    with pytest.raises(FrequencyError):
        render_top("nope")  # type: ignore[arg-type]
