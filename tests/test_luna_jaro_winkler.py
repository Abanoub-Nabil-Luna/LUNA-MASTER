"""اختبارات luna_jaro_winkler — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_jaro_winkler import (
    best_candidate,
    dedupe_fuzzy,
    is_match,
    jaro,
    jaro_winkler,
)


def test_jaro_identical():
    assert jaro("نص", "نص") == 1.0
    assert jaro("", "") == 1.0


def test_jaro_disjoint():
    assert jaro("abc", "xyz") == 0.0


def test_jaro_empty_vs_nonempty():
    assert jaro("", "abc") == 0.0
    assert jaro("abc", "") == 0.0


def test_jaro_known_value():
    score = jaro("MARTHA", "MARHTA")
    assert abs(score - 0.944444) < 1e-4


def test_jaro_winkler_boosts_prefix():
    plain = jaro("AHMED", "AHMAD")
    boosted = jaro_winkler("AHMED", "AHMAD")
    assert boosted > plain


def test_jaro_winkler_bounds():
    for pair in [("abc", "abd"), ("xyz", "abc"), ("", "abc")]:
        score = jaro_winkler(*pair)
        assert 0.0 <= score <= 1.0


def test_jaro_winkler_perfect():
    assert jaro_winkler("كتاب", "كتاب") == 1.0


def test_similarity_alias():
    assert jaro_winkler("أحمد", "أحمد") == jaro_winkler("أحمد", "أحمد")


def test_is_match_threshold():
    assert is_match("أحمد", "أحمد", 0.9) is True
    assert is_match("abc", "xyz", 0.9) is False


def test_best_candidate():
    text, score = best_candidate("أحمده", ["أحمد", "محمود", "سارة"])
    assert text == "أحمد"
    assert score > 0.8


def test_best_candidate_none():
    text, score = best_candidate("زي", ["أحمد"], threshold=0.99)
    assert text is None
    assert score == 0.0


def test_dedupe_fuzzy():
    items = ["أحمد محمد", "أحمد محمد.", "سارة علي"]
    kept = dedupe_fuzzy(items, threshold=0.9)
    assert len(kept) == 2
    assert kept[0] == "أحمد محمد"
