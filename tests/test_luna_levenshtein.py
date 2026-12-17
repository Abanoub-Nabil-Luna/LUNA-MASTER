"""اختبارات luna_levenshtein — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_levenshtein import (
    closest,
    damerau_levenshtein,
    distance,
    distance_bounded,
    normalized_distance,
    operations,
    similarity,
)


def test_distance_basics():
    assert distance("kitten", "sitting") == 3
    assert distance("flaw", "lawn") == 2
    assert distance("", "abc") == 3
    assert distance("abc", "") == 3
    assert distance("same", "same") == 0


def test_distance_arabic():
    assert distance("قطة", "قطعة") == 2
    assert distance("سلام", "سلام") == 0


def test_distance_symmetric():
    assert distance("abc", "abd") == distance("abd", "abc")


def test_distance_bounded_hit():
    assert distance_bounded("kitten", "sitting", 3) == 3


def test_distance_bounded_exceeds():
    assert distance_bounded("kitten", "sitting", 2) == 3


def test_distance_bounded_length_shortcut():
    assert distance_bounded("abcdef", "a", 1) == 2


def test_distance_bounded_negative():
    try:
        distance_bounded("a", "b", -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_similarity():
    assert similarity("abc", "abc") == 1.0
    assert similarity("", "") == 1.0
    assert 0 <= similarity("abcd", "abxy") < 1


def test_operations_identity():
    ops = operations("abc", "abc")
    assert all(op[0] == "match" for op in ops)
    assert len(ops) == 3


def test_operations_single_replace():
    ops = operations("cat", "car")
    kinds = [op[0] for op in ops]
    assert "replace" in kinds
    assert len([k for k in kinds if k != "match"]) == 1


def test_operations_insert_delete():
    assert len([op for op in operations("abc", "axbc") if op[0] == "insert"]) == 1
    assert len([op for op in operations("axbc", "abc") if op[0] == "delete"]) == 1


def test_operations_count_matches_distance():
    for a, b in [("kitten", "sitting"), ("صباح", "مساء"), ("x", "xyz")]:
        edits = len([op for op in operations(a, b) if op[0] != "match"])
        assert edits == distance(a, b), (a, b)


def test_normalized_distance():
    assert normalized_distance("", "") == 0.0
    assert normalized_distance("abcd", "abzz") == 0.5


def test_closest():
    got = closest("cat", ["bat", "cot", "dog", "cut"], limit=2)
    assert got[0][1] in ("bat", "cot", "cut")
    assert len(got) == 2


def test_closest_bad_limit():
    try:
        closest("a", ["a"], limit=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_damerau_transposition():
    assert damerau_levenshtein("ab", "ba") == 1
    assert distance("ab", "ba") == 2
    assert damerau_levenshtein("ca", "abc") == 2
