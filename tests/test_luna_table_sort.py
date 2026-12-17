"""اختبارات luna_table_sort — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_table_sort import (
    dedupe_stable,
    group_by,
    group_count,
    multi_sort,
    natural_key,
    paginate,
    rank,
    sort_by_length,
    sort_rows,
    top_n,
)


def test_natural_key_numbers_within_text():
    items = ["file10", "file2", "file1"]
    assert sort_rows(items, reverse=False) == ["file1", "file2", "file10"]


def test_natural_key_mixed():
    assert natural_key("a12b")[0][2] == "a"
    assert natural_key("a12b")[1][1] == 12


def test_sort_rows_none_last():
    rows = [5, None, 1]
    assert sort_rows(rows)[0] == 1


def test_sort_rows_reverse():
    assert sort_rows([3, 1, 2], reverse=True) == [3, 2, 1]


def test_sort_rows_by_column():
    rows = [{"n": 3}, {"n": 1}, {"n": 2}]
    assert [r["n"] for r in sort_rows(rows, key="n")] == [1, 2, 3]


def test_multi_sort_two_keys():
    rows = [
        {"g": "b", "v": 2},
        {"g": "a", "v": 2},
        {"g": "a", "v": 1},
    ]
    out = multi_sort(rows, [("g", False), ("v", True)])
    assert [(r["g"], r["v"]) for r in out] == [("a", 2), ("a", 1), ("b", 2)]


def test_sort_by_length():
    assert sort_by_length(["ccc", "a", "bb"]) == ["a", "bb", "ccc"]


def test_group_by():
    rows = [{"t": "a"}, {"t": "b"}, {"t": "a"}]
    groups = group_by(rows, "t")
    assert len(groups["a"]) == 2
    assert len(groups["b"]) == 1


def test_group_count():
    assert group_count([1, 1, 2], None) == {1: 2, 2: 1}


def test_top_n():
    rows = [{"s": 10}, {"s": 30}, {"s": 20}]
    assert [r["s"] for r in top_n(rows, "s", 2)] == [30, 20]


def test_top_n_negative():
    try:
        top_n([{"s": 1}], "s", -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rank_ties():
    rows = [{"s": 50}, {"s": 90}, {"s": 50}]
    ranked = rank(rows, "s")
    assert ranked[0][0] == 1
    assert ranked[1][0] == 2
    assert ranked[2][0] == 2


def test_dedupe_stable():
    assert dedupe_stable([1, 2, 1, 3, 2]) == [1, 2, 3]


def test_paginate():
    rows = list(range(25))
    assert paginate(rows, page=1, size=10) == list(range(10))
    assert paginate(rows, page=3, size=10) == [20, 21, 22, 23, 24]


def test_paginate_errors():
    try:
        paginate([1], page=0)
        assert False, "expected ValueError"
    except ValueError:
        pass
