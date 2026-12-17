"""اختبارات luna_fuzzy_ratio — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fuzzy_ratio import (
    best_match,
    hamming_ratio,
    is_similar,
    partial_ratio,
    ratio,
    starts_with_ratio,
    token_set_ratio,
    token_sort_ratio,
    top_matches,
)


def test_ratio_identical():
    assert ratio("نفس النص", "نفس النص") == 100.0


def test_ratio_empty_pair():
    assert ratio("", "") == 100.0
    assert ratio("أ", "") == 0.0


def test_ratio_partial_common():
    score = ratio("abcd", "abxd")
    assert 50.0 < score < 100.0


def test_ratio_completely_different():
    assert ratio("abc", "xyz") == 0.0


def test_partial_ratio_substring():
    assert partial_ratio("كتاب", "أخذ الكتاب من المكتبة") == 100.0


def test_partial_ratio_no_match():
    score = partial_ratio("قلم", "كتاب دفتر مسطرة")
    assert score < 60.0


def test_token_set_order_free():
    assert token_set_ratio("أكل التفاح أحمد", "أحمد أكل التفاح") == 100.0


def test_token_set_partial():
    score = token_set_ratio("أحمد أكل التفاح", "أحمد أكل التفاح الأخضر")
    assert score > 60.0


def test_token_sort():
    assert token_sort_ratio("ب أحمد أ", "أ ب أحمد") == 100.0


def test_best_match():
    choices = ["القاهرة", "الإسكندرية", "أسوان"]
    text, score = best_match("القاهرة")
    assert text is None
    text, score = best_match("القاهره", choices)
    assert text == "القاهرة"
    assert score > 70.0


def test_best_match_min_score():
    text, score = best_match("زي", ["القاهرة", "أسوان"], min_score=80.0)
    assert text is None


def test_top_matches_order():
    choices = ["كتاب أحمد", "كتاب سارة", "قلم"]
    top = top_matches("كتاب أحمد", choices, limit=2)
    assert top[0][0] == "كتاب أحمد"
    assert top[0][1] == 100.0
    assert len(top) == 2


def test_is_similar_threshold():
    assert is_similar("نص", "نص", 90.0) is True
    assert is_similar("abc", "xyz", 50.0) is False


def test_hamming_ratio():
    assert hamming_ratio("abcd", "abxd") == 75.0
    assert hamming_ratio("abc", "abcd") == 0.0
    assert hamming_ratio("", "") == 0.0


def test_starts_with_ratio():
    assert starts_with_ratio("القاه", "القاهرة الكبرى") == 100.0
    assert starts_with_ratio("الإسك", "القاهرة") == 0.0
