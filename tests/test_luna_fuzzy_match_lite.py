"""اختبارات luna_fuzzy_match_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fuzzy_match_lite import (
    _levenshtein,
    best_match,
    matches_above,
    prefix_similarity,
    similarity_ratio,
)


def test_levenshtein():
    assert _levenshtein("kitten", "sitting") == 3
    assert _levenshtein("", "abc") == 3
    assert _levenshtein("same", "same") == 0


def test_similarity():
    assert similarity_ratio("abc", "abc") == 1.0
    assert similarity_ratio("", "") == 1.0
    value = similarity_ratio("abc", "abd")
    assert 0.6 <= value < 0.7


def test_best_match():
    candidates = ["hello", "hallo", "world"]
    assert best_match("helo", candidates) == "hello"
    assert best_match("x", []) is None


def test_matches_above():
    out = matches_above("abc", ["abc", "xyz"], 0.9)
    assert out == ["abc"]
    try:
        matches_above("a", ["a"], 1.5)
        assert False
    except ValueError:
        pass


def test_prefix():
    assert prefix_similarity("hello", "help") == 3
    assert prefix_similarity("abc", "xyz") == 0
