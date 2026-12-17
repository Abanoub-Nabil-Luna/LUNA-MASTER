"""اختبارات luna_sort_by_keys — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sort_by_keys import (
        group_sorted_top,
        multi_level_compare,
        sort_by_keys,
        sort_by_length,
        sort_mixed_safe,
        sort_records,
        stable_rank,
)


RECORDS = [
        {"name": "b", "score": 5},
        {"name": "a", "score": 9},
        {"name": "c", "score": 5},
]


def test_sort_by_keys():
        out = sort_by_keys(RECORDS, [("score", "desc"), ("name", "asc")])
        assert out[0]["name"] == "a"
        assert [r["name"] for r in out[1:]] == ["b", "c"]


def test_sort_records():
        out = sort_records(RECORDS, "score")
        assert out[0]["score"] == 5
        out_desc = sort_records(RECORDS, "score", reverse=True)
        assert out_desc[0]["score"] == 9


def test_sort_by_length():
        assert sort_by_length(["ccc", "a", "bb"]) == ["a", "bb", "ccc"]


def test_sort_mixed_safe():
        assert sort_mixed_safe([2, "a", 1, "b"]) == [1, 2, "a", "b"]
        assert sort_mixed_safe([True, 3, False]) == [False, True, 3]


def test_multi_level_compare():
        a = {"x": 1, "y": 2}
        b = {"x": 1, "y": 9}
        assert multi_level_compare(a, b, [("x", "asc")]) == 0
        assert multi_level_compare(a, b, [("y", "asc")]) == -1
        assert multi_level_compare(a, b, [("y", "desc")]) == 1


def test_stable_rank():
        ranks = stable_rank(RECORDS, "score")
        assert ranks == [2, 1, 3]


def test_group_sorted_top():
        out = group_sorted_top(RECORDS, "score", 1)
        assert out == [{"name": "a", "score": 9}]
