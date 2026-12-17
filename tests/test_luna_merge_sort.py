"""اختبارات luna_merge_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_merge_sort import (
        inversion_count,
        merge_sort,
        merge_sorted_streams,
        runs_of_order,
)


def test_merge_sort_basic():
        assert merge_sort([5, 2, 9, 1]) == [1, 2, 5, 9]
        assert merge_sort([]) == []
        assert merge_sort([1]) == [1]


def test_merge_sort_key():
        words = ["bb", "a", "ccc"]
        assert merge_sort(words, key=len) == ["a", "bb", "ccc"]


def test_merge_sort_reverse():
        assert merge_sort([1, 3, 2], reverse=True) == [3, 2, 1]


def test_merge_sort_stable():
        records = [{"k": 1, "id": "a"}, {"k": 1, "id": "b"}, {"k": 0, "id": "c"}]
        out = merge_sort(records, key=lambda r: r["k"])
        assert [r["id"] for r in out] == ["c", "a", "b"]


def test_merge_sorted_streams():
        assert merge_sorted_streams([1, 3], [2, 4]) == [1, 2, 3, 4]


def test_inversion_count():
        assert inversion_count([2, 1]) == 1
        assert inversion_count([3, 2, 1]) == 3
        assert inversion_count([1, 2, 3]) == 0


def test_runs_of_order():
        assert runs_of_order([1, 2, 0, 5, 6]) == [3, 1, 2]
        assert runs_of_order([]) == []
