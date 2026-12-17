"""اختبارات luna_record_filter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_record_filter import (
    filter_by_field,
    filter_numeric_range,
    group_count,
    sort_records,
    unique_by,
)


RECORDS = [
    {"name": "أ", "age": 30},
    {"name": "ب", "age": 20},
    {"name": "ج", "age": 30},
]


def test_by_field():
    assert filter_by_field(RECORDS, "age", 30) == [RECORDS[0], RECORDS[2]]
    assert filter_by_field(RECORDS, "name", "أ") == [RECORDS[0]]
    assert filter_by_field(RECORDS, "x", None) == []


def test_numeric_range():
    out = filter_numeric_range(RECORDS, "age", 20, 25)
    assert out == [RECORDS[1]]
    assert filter_numeric_range(RECORDS, "name", 0, 9) == []


def test_sort():
    ordered = sort_records(RECORDS, "age")
    assert [r["name"] for r in ordered] == ["ب", "أ", "ج"]
    desc = sort_records(RECORDS, "age", descending=True)
    assert [r["name"] for r in desc] == ["أ", "ج", "ب"]


def test_unique():
    unique = unique_by(RECORDS, "age")
    assert [r["name"] for r in unique] == ["أ", "ب"]


def test_group_count():
    assert group_count(RECORDS, "age") == {30: 2, 20: 1}

