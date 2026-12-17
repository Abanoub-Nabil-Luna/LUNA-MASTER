"""اختبارات فروق المجموعات: أعداد دقيقة، نسب مختزلة، ورفض التكرار."""

import pytest

from modules.core.luna_set_diff import (
    SetDiffError,
    change_ratio,
    diff_sets,
    jaccard,
    render_set_diff,
)


# -- الفروق -------------------------------------------------------------------

def test_added_removed_kept_sorted():
    report = diff_sets(["ب", "أ", "ج"], ["ج", "د", "أ"])
    assert report.added == ("د",)
    assert report.removed == ("ب",)
    assert report.kept == ("أ", "ج")
    assert report.changed_count == 2


def test_identical_sets_all_kept():
    report = diff_sets(["أ", "ب"], ["ب", "أ"])
    assert report.added == () and report.removed == ()
    assert report.kept == ("أ", "ب")
    assert change_ratio(report) == (0, 1)
    assert jaccard(report) == (1, 1)


def test_empty_inputs():
    empty = diff_sets([], [])
    assert empty.kept == () and change_ratio(empty) == (0, 1)
    fresh = diff_sets([], ["أ", "ب"])
    assert fresh.added == ("أ", "ب")
    assert jaccard(fresh) == (0, 1)


# -- النسب --------------------------------------------------------------------

def test_change_ratio_and_jaccard_reduced():
    report = diff_sets(["أ", "ب", "ج", "د"], ["ج", "د", "هـ", "و"])
    # أضيف 2، حُذف 2، بقي 2 → التغير 4/6 = 2/3، جاكارد 2/6 = 1/3
    assert change_ratio(report) == (2, 3)
    assert jaccard(report) == (1, 3)


def test_validation_rejects_duplicates_and_bad_types():
    with pytest.raises(SetDiffError) as dup:
        diff_sets(["أ", "أ"], [])
    assert dup.value.code == "duplicate_id"
    with pytest.raises(SetDiffError) as wrong_type:
        diff_sets("مجموعة", [])  # type: ignore[arg-type]
    assert wrong_type.value.code == "before_invalid"
    with pytest.raises(SetDiffError) as bad_id:
        diff_sets(["أ"], ["  "])
    assert bad_id.value.code == "after_invalid"
    with pytest.raises(SetDiffError) as empty_id:
        diff_sets([""], [])
    assert empty_id.value.code == "before_invalid"


# -- العرض الحتمي -------------------------------------------------------------

def test_render_set_diff_deterministic_arabic():
    report = diff_sets(["قديم"], ["قديم", "جديد"])
    once = render_set_diff(report, label="المكونات")
    assert once == render_set_diff(report, label="المكونات")
    assert once.startswith("المكونات — أضيف: 1 | حُذف: 0 | بقي: 1 | التغير: 1/2")
    assert "+ جديد" in once
    with pytest.raises(SetDiffError) as bad_label:
        render_set_diff(report, label="  ")
    assert bad_label.value.code == "label_invalid"
    with pytest.raises(SetDiffError):
        render_set_diff("nope")  # type: ignore[arg-type]
