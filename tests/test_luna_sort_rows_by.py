"""اختبارات luna_sort_rows_by — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sort_rows_by import (
    is_sorted_by,
    multi_key_max,
    sort_by_length,
    sort_rows_by,
    stable_rank_order,
)


ROWS = [
    {"a": 2, "b": 1},
    {"a": 1, "b": 2},
    {"a": 2, "b": 0},
]


def test_multi_key():
    ordered = sort_rows_by(ROWS, [("a", False), ("b", False)])
    assert ordered[0]["b"] == 2
    assert ordered[1]["b"] == 1
    assert ordered[2]["b"] == 0


def test_descending():
    ordered = sort_rows_by(ROWS, [("b", True)])
    assert [r["b"] for r in ordered] == [2, 1, 0]


def test_missing_field_last():
    rows = [{"x": 1}, {"a": 5}]
    ordered = sort_rows_by(rows, [("a", False)])
    assert ordered[-1] == {"x": 1}


def test_by_length():
    assert sort_by_length(["bb", "a", "ccc"]) == ["a", "bb", "ccc"]
    assert sort_by_length(["bb", "a"], descending=True) == ["bb", "a"]


def test_rank_order():
    assert stable_rank_order([("b", 5), ("a", 5), ("c", 9)]) == [("c", 9), ("a", 5), ("b", 5)]


def test_helpers():
    assert multi_key_max(ROWS, ["a", "b"]) == {"a": 2, "b": 1}
    assert multi_key_max([], ["a"]) is None
    assert is_sorted_by([{"v": 1}, {"v": 2}], "v") is True
    assert is_sorted_by([{"v": 2}, {"v": 1}], "v") is False
