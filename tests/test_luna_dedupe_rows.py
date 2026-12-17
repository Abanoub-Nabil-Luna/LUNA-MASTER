"""اختبارات luna_dedupe_rows — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dedupe_rows import (
    dedupe_rows,
    distinct_values,
    duplicate_count,
    duplicate_groups,
    keep_last,
)


def test_dedupe_full():
    rows = [{"a": 1}, {"a": 1}, {"a": 2}]
    assert dedupe_rows(rows) == [{"a": 1}, {"a": 2}]
    assert duplicate_count(rows) == 1


def test_dedupe_by_keys():
    rows = [{"a": 1, "b": 1}, {"a": 1, "b": 2}]
    assert len(dedupe_rows(rows, keys=["a"])) == 1
    assert len(dedupe_rows(rows, keys=["a", "b"])) == 2


def test_lists():
    rows = [[1, 2], [1, 2], [3]]
    assert dedupe_rows(rows) == [[1, 2], [3]]
    assert dedupe_rows(rows, keys=[0]) == [[1, 2], [3]]


def test_groups():
    rows = [{"k": "x"}, {"k": "x"}, {"k": "y"}]
    groups = duplicate_groups(rows, ["k"])
    assert groups == {("x",): 2}


def test_keep_last():
    rows = [{"a": 1, "v": "first"}, {"a": 1, "v": "second"}]
    kept = keep_last(rows, ["a"])
    assert kept == [{"a": 1, "v": "second"}]


def test_distinct():
    rows = [{"f": 2}, {"f": 1}, {"f": 2}]
    assert distinct_values(rows, "f") == [1, 2]
