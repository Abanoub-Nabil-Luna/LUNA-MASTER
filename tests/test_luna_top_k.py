"""اختبارات luna_top_k — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_top_k import (
        bottom_k,
        cutoff_threshold,
        median_of,
        nlargest_pairs,
        percentile,
        top_k,
        top_k_indices,
        top_k_stable,
)


def test_top_k():
        assert top_k([5, 1, 9, 3], 2) == [9, 5]
        assert top_k([1], 5) == [1]
        assert top_k([], 3) == []
        assert top_k([2, 2], 1) == [2]


def test_bottom_k():
        assert bottom_k([5, 1, 9, 3], 2) == [1, 3]


def test_top_k_with_key():
        words = ["bb", "a", "ccc"]
        assert top_k(words, 2, key=len) == ["ccc", "bb"]


def test_top_k_indices():
        assert top_k_indices([40, 10, 30, 20], 2) == [0, 2]


def test_nlargest_pairs():
        pairs = [("a", 3), ("b", 9), ("c", 9)]
        assert nlargest_pairs(pairs, 2) == [("b", 9), ("c", 9)]


def test_percentile():
        assert percentile([1, 2, 3, 4], 0) == 1
        assert percentile([1, 2, 3, 4], 100) == 4
        assert abs(percentile([1, 2, 3, 4], 50) - 2.5) < 1e-9


def test_percentile_empty():
        try:
                percentile([], 50)
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_median_of():
        assert median_of([1, 2, 3]) == 2
        assert abs(median_of([1, 2]) - 1.5) < 1e-9


def test_cutoff_threshold():
        assert cutoff_threshold([9, 5, 1, 7], 2) == 7


def test_top_k_stable():
        assert top_k_stable([5, 9, 5, 9], 2) == [9, 9]
