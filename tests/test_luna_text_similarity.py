"""اختبارات تشابه النصوص: تطبيع عربي حرفي، Jaccard، وكشف أزواج حتمي."""

import pytest

from modules.core.luna_text_similarity import (
    TextSimilarityError,
    find_duplicates,
    normalize_text,
    render_duplicates,
    similarity,
    tokens,
)


# -- التطبيع ------------------------------------------------------------------

def test_normalize_strips_diacritics_tatweel_and_spaces():
    assert normalize_text("مُحَمَّـد") == "محمد"
    assert normalize_text("  سلامٌ   عليكم  ") == "سلام عليكم"


def test_normalize_unifies_alef_ya_and_taa_marbuta():
    assert normalize_text("أحمد إسلام آية") == "احمد اسلام ايه"
    assert normalize_text("مدرسة") == "مدرسه"
    assert normalize_text("على") == "علي"


def test_normalize_rejects_non_text_and_overlong():
    with pytest.raises(TextSimilarityError) as wrong_type:
        normalize_text(5)  # type: ignore[arg-type]
    assert wrong_type.value.code == "text_invalid"
    with pytest.raises(TextSimilarityError) as too_long:
        normalize_text("س" * 10_001)
    assert too_long.value.code == "text_too_long"


# -- الرموز والتشابه ----------------------------------------------------------

def test_tokens_drop_short_and_casefold():
    assert tokens("This is a Test of tokens") == frozenset({"this", "test", "tokens", "of"})
    assert tokens(".. !! ؟؟") == frozenset()


def test_similarity_identical_after_normalization():
    assert similarity("مُحَمَّد أحمد", "محمد احمد") == 1.0


def test_similarity_partial_and_disjoint():
    score = similarity("دليل استخدام الشبكة", "دليل استخدام الطابعة")
    assert 0.0 < score < 1.0
    assert similarity("الشبكة", "الطابعة") == 0.0


def test_similarity_empty_texts_score_zero_not_one():
    # نصان فارغان ليسا "متطابقين" — الصفر يمنع دمج ملاحظات فارغة.
    assert similarity("", "") == 0.0
    assert similarity("؟", "؟") == 0.0


# -- كشف التكرار ---------------------------------------------------------------

def test_find_duplicates_ordered_and_thresholded():
    items = [
        ("a", "دليل استخدام الشبكة اليوم"),
        ("b", "دليل استخدام الشبكة غدًا"),
        ("c", "وصفة كعكة الشوكولاتة"),
        ("d", "دليل استخدام الشبكة اليوم"),  # مطابق تمامًا لـ a
    ]
    pairs = find_duplicates(items, threshold=0.6)
    assert pairs[0] == ("a", "d", 1.0) or (pairs[0].first_id, pairs[0].second_id, pairs[0].score) == ("a", "d", 1.0)
    ids_of = [(pair.first_id, pair.second_id) for pair in pairs]
    assert ("a", "b") in ids_of
    assert ("c", "a") not in ids_of and ("c", "b") not in ids_of
    # الترتيب: تنازلي بالدرجة ثم بالمعرفين.
    scores = [pair.score for pair in pairs]
    assert scores == sorted(scores, reverse=True)


def test_find_duplicates_validation():
    with pytest.raises(TextSimilarityError) as dup:
        find_duplicates([("a", "نص"), ("a", "نص آخر")])
    assert dup.value.code == "item_id_duplicate"
    with pytest.raises(TextSimilarityError) as bad_threshold:
        find_duplicates([("a", "نص")], threshold=1.5)
    assert bad_threshold.value.code == "threshold_invalid"
    with pytest.raises(TextSimilarityError) as not_list:
        find_duplicates("nope")  # type: ignore[arg-type]
    assert not_list.value.code == "items_invalid"


def test_find_duplicates_respects_item_cap():
    items = [("i{}".format(index), "نص {}".format(index)) for index in range(501)]
    with pytest.raises(TextSimilarityError) as too_many:
        find_duplicates(items)
    assert too_many.value.code == "too_many_items"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_duplicates_deterministic_arabic():
    pairs = find_duplicates([("x1", "نص واحد مشترك"), ("x2", "نص واحد مشترك")], threshold=0.9)
    rendered = render_duplicates(pairs)
    assert rendered == render_duplicates(pairs)
    assert rendered.startswith("التكرار القريب — أزواج: 1")
    assert "- x1 ≈ x2 (1.00)" in rendered
    empty = render_duplicates(())
    assert empty == "التكرار القريب — أزواج: 0"
    with pytest.raises(TextSimilarityError):
        render_duplicates(["nope"])  # type: ignore[arg-type]
