"""اختبارات luna_interleave — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_interleave import (
    alternate_case,
    balanced_interleave,
    interleave,
    interleave_fixed,
    merge_sorted,
    weave_lists,
    zip_exact,
)


def test_interleave():
    assert interleave([1, 2], ["a", "b"]) == [1, "a", 2, "b"]
    assert interleave([1, 2, 3], ["x"]) == [1, "x", 2, 3]
    assert interleave() == []


def test_interleave_three():
    assert interleave([1, 2], [10, 20], [100]) == [1, 10, 100, 2, 20]


def test_interleave_fixed():
    assert interleave_fixed([[1, 2, 3], ["a"]], fill="-") == [1, "a", 2, "-", 3, "-"]


def test_interleave_fixed_empty():
    assert interleave_fixed([]) == []


def test_merge_sorted():
    assert merge_sorted([1, 3, 5], [2, 4, 6]) == [1, 2, 3, 4, 5, 6]
    assert merge_sorted([], [1]) == [1]
    assert merge_sorted([2], [1]) == [1, 2]


def test_zip_exact():
    assert zip_exact([1, 2, 3], ["a", "b"]) == [(1, "a"), (2, "b")]
    assert zip_exact() == []


def test_alternate_case():
    assert alternate_case("hello") == "HeLlO"
    assert alternate_case("ab cd") == "Ab Cd"
    assert alternate_case("") == ""


def test_weave_lists():
    out = weave_lists([1, 2, 3, 4], ["a", "b"], ratio=(2, 1))
    assert out == [1, 2, "a", 3, 4, "b"]


def test_weave_bad_ratio():
    try:
        weave_lists([1], ["a"], ratio=(0, 1))
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_balanced_interleave():
    assert balanced_interleave([1, 2], ["a", "b"]) == [1, "a", 2, "b"]
    assert balanced_interleave([1, 2, 3], ["a"]) == [1, "a", 2, 3]
    assert balanced_interleave([], [1]) == [1]
