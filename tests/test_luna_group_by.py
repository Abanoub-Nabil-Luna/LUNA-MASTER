"""اختبارات luna_group_by — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_group_by import (
    chunk_by_runs,
    flatten_groups,
    group_avg,
    group_by,
    group_count,
    group_sum,
    index_by,
    partition,
    pivot_counts,
    top_groups,
    unique_keys,
)


WORDS = ["تفاحة", "موز", "تفاحة", "كرز", "موز", "تفاحة"]


def first_letter(word):
    return word[0]


def test_group_by():
    groups = group_by(WORDS, first_letter)
    assert groups["ت"] == ["تفاحة", "تفاحة", "تفاحة"]
    assert groups["م"] == ["موز", "موز"]
    assert groups["ك"] == ["كرز"]


def test_group_count():
    counts = group_count(WORDS, first_letter)
    assert counts == {"ت": 3, "م": 2, "ك": 1}


def test_index_by():
    index = index_by([("a", 1), ("b", 2), ("a", 9)], lambda kv: kv[0])
    assert index == {"a": ("a", 9), "b": ("b", 2)}


def test_unique_keys():
    assert unique_keys(WORDS, first_letter) == ["ت", "م", "ك"]


def test_partition():
    evens, odds = partition(range(6), lambda n: n % 2 == 0)
    assert evens == [0, 2, 4]
    assert odds == [1, 3, 5]


def test_chunk_by_runs():
    runs = chunk_by_runs([1, 1, 2, 2, 1], lambda x: x)
    assert runs == [(1, [1, 1]), (2, [2, 2]), (1, [1])]


def test_top_groups():
    out = top_groups(WORDS, first_letter, limit=2)
    assert out[0] == ("ت", 3)
    assert out[1] == ("م", 2)


def test_group_sum():
    items = [("أ", 5), ("ب", 3), ("أ", 2)]
    totals = group_sum(items, lambda kv: kv[0], lambda kv: kv[1])
    assert totals == {"أ": 7, "ب": 3}


def test_group_avg():
    items = [("أ", 5), ("ب", 3), ("أ", 2)]
    avgs = group_avg(items, lambda kv: kv[0], lambda kv: kv[1])
    assert avgs == {"أ": 3.5, "ب": 3.0}


def test_pivot_counts():
    items = [("رياضي", "طويل"), ("رياضي", "قصير"), ("فنان", "طويل")]
    table = pivot_counts(items, lambda x: x[0], lambda x: x[1])
    assert table["رياضي"] == {"طويل": 1, "قصير": 1}
    assert table["فنان"] == {"طويل": 1}


def test_flatten_groups():
    groups = {"a": [1, 2], "b": [3]}
    assert flatten_groups(groups) == [1, 2, 3]
