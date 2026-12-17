"""اختبارات luna_levenshtein2 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_levenshtein2 import (
        damerau_levenshtein,
        levenshtein_bounded,
        similarity_ratio,
        suggest,
        within_distance,
)


def test_levenshtein_bounded_exact():
        assert levenshtein_bounded("kitten", "sitting", 10) == 3
        assert levenshtein_bounded("abc", "abc", 0) == 0


def test_levenshtein_bounded_exceeds():
        assert levenshtein_bounded("kitten", "sitting", 2) == 3


def test_levenshtein_length_shortcut():
        assert levenshtein_bounded("abcd", "a", 1) == 2


def test_within_distance():
        assert within_distance("hello", "hallo", 1) is True
        assert within_distance("hello", "world", 1) is False


def test_suggest():
        options = ["save", "same", "sale", "salt"]
        assert suggest("sane", options, 1) == ["same", "sale", "save"]


def test_damerau_transposition():
        assert damerau_levenshtein("ab", "ba") == 1
        assert damerau_levenshtein("abc", "acb") == 1
        assert damerau_levenshtein("kitten", "sitting") == 3


def test_similarity_ratio():
        assert similarity_ratio("abc", "abc") == 1.0
        assert similarity_ratio("abc", "abd") == 2 / 3
        assert similarity_ratio("", "") == 1.0
