"""اختبارات luna_remove_dupes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_remove_dupes import (
    count_unique,
    duplicate_indices,
    duplicates,
    dedupe_sorted_pairs,
    fuzzy_unique,
    keep_counts,
    remove_adjacent_dupes,
    unique,
    unique_by,
    unique_ratio,
)


def test_unique():
    assert unique([1, 2, 1, 3, 2]) == [1, 2, 3]
    assert unique([]) == []


def test_unique_by():
    words = ["كتاب", "كتب", "قلم"]
    out = unique_by(words, lambda w: w[0])
    assert out == ["كتاب", "قلم"]


def test_duplicates():
    assert duplicates([1, 2, 1, 3, 2, 1]) == [1, 2]
    assert duplicates([1, 2]) == []


def test_duplicate_indices():
    assert duplicate_indices(["a", "b", "a", "b"]) == [2, 3]
    assert duplicate_indices([1]) == []


def test_dedupe_sorted_pairs():
    out = dedupe_sorted_pairs([(1, 2), (2, 1), (3, 4)])
    assert out == [(1, 2), (3, 4)]


def test_keep_counts():
    assert keep_counts([1, 1, 1, 2], max_each=2) == [1, 1, 2]


def test_keep_counts_bad():
    try:
        keep_counts([1], max_each=0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_remove_adjacent_dupes():
    assert remove_adjacent_dupes([1, 1, 2, 2, 2, 1]) == [1, 2, 1]
    assert remove_adjacent_dupes([]) == []


def test_fuzzy_unique():
    texts = ["مُحَمَّد", "محمد", "أحمد"]
    out = fuzzy_unique(texts, lambda t: t.replace("َ", "").replace("ُ", "").replace("َّ", ""))
    assert out[0] == "مُحَمَّد"
    assert len(out) == 2


def test_count_unique():
    assert count_unique([1, 1, 2]) == 2
    assert count_unique([]) == 0


def test_unique_ratio():
    assert unique_ratio([1, 1, 2]) == 0.6667
    assert unique_ratio([]) == 0.0
    assert unique_ratio([5]) == 1.0
