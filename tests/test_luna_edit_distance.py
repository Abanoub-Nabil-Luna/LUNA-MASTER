"""اختبارات مسافة التحرير: دقة التعريف، السقف المبكر، وأقرب مرشح."""

import pytest

from modules.core.luna_edit_distance import (
    CandidateMatch,
    DistanceError,
    capped_distance,
    closest_match,
    similar_within,
)


# -- الدقة --------------------------------------------------------------------

def test_exact_distances_by_definition():
    assert capped_distance("قط", "قط") == 0
    assert capped_distance("قط", "قطط") == 1        # إدراج
    assert capped_distance("قطط", "قط") == 1        # حذف
    assert capped_distance("قطة", "قطط") == 1       # استبدال
    assert capped_distance("kitten", "sitting") == 3
    assert capped_distance("", "أي شيء") == 6
    assert capped_distance("flaw", "lawn") == 2


def test_symmetry():
    assert capped_distance("الوكيل", "الوكايل") == capped_distance("الوكايل", "الوكيل")


def test_validation_codes():
    with pytest.raises(DistanceError) as wrong_type:
        capped_distance(5, "نص")  # type: ignore[arg-type]
    assert wrong_type.value.code == "first_invalid"
    with pytest.raises(DistanceError) as bad_cutoff:
        capped_distance("أ", "ب", max_distance=-1)
    assert bad_cutoff.value.code == "cutoff_invalid"
    with pytest.raises(DistanceError) as bad_ratio:
        similar_within("أ", "ب", max_ratio=1.5)
    assert bad_ratio.value.code == "ratio_invalid"


# -- السقف --------------------------------------------------------------------

def test_cutoff_returns_none_beyond_bound():
    assert capped_distance("aaaaaaaaaa", "bbbbbbbbbb", max_distance=3) is None
    assert capped_distance("kitten", "sitting", max_distance=2) is None
    assert capped_distance("kitten", "sitting", max_distance=3) == 3


def test_cutoff_length_shortcut():
    # فرق الطول وحده يتجاوز السقف: None بلا حساب كامل.
    assert capped_distance("س" * 50, "ص" * 10, max_distance=5) is None


def test_similar_within_ratio_semantics():
    assert similar_within("قط", "قط")
    assert similar_within("abcdef", "abcxef", max_ratio=0.2)     # مسافة 1 من طول 6
    assert not similar_within("abcdef", "xyzxef", max_ratio=0.2)
    assert similar_within("", "")
    assert not similar_within("س" * 10, "ص" * 10, max_ratio=0.5)


# -- أقرب مرشح ----------------------------------------------------------------

def test_closest_match_deterministic_tie_break():
    candidates = [("b-ثاني", "قطط"), ("a-أول", "قطط"), ("c-بعيد", "أسد")]
    match = closest_match("قط", candidates, max_distance=2)
    assert match == CandidateMatch(candidate_id="a-أول", distance=1) or match.candidate_id == "a-أول"
    assert match.distance == 1


def test_closest_match_none_when_all_beyond_cutoff():
    assert closest_match("قط", [("بعيد", "فيلا")], max_distance=1) is None
    assert closest_match("قط", []) is None


def test_closest_match_validation():
    with pytest.raises(DistanceError) as bad_list:
        closest_match("قط", "قائمة")  # type: ignore[arg-type]
    assert bad_list.value.code == "candidates_invalid"
    with pytest.raises(DistanceError) as bad_id:
        closest_match("قط", [("", "قطط")])
    assert bad_id.value.code == "candidate_id_invalid"
