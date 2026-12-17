"""اختبارات luna_header_align — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_header_align import (
    header_case_conflicts,
    header_mapping,
    normalize_header,
    reorder_to_match,
    unmatched_columns,
)


def test_normalize():
    assert normalize_header("First Name") == "first_name"
    assert normalize_header("  AGE ") == "age"


def test_mapping():
    mapping = header_mapping(["First Name", "AGE"], ["age", "first name"])
    assert mapping == {"First Name": "first name", "AGE": "age"}


def test_unmatched():
    assert unmatched_columns(["a", "z"], ["a"]) == ["z"]
    assert unmatched_columns([], ["a"]) == []


def test_reorder():
    records = [{"b": 2, "a": 1}]
    rows = reorder_to_match(records, ["a", "b"])
    assert rows == [{"a": 1, "b": 2}]
    rows = reorder_to_match(records, ["a", "c"])
    assert rows == [{"a": 1, "c": None}]


def test_case_conflicts():
    assert header_case_conflicts(["Name", "NAME", "age"]) == ["name"]
    assert header_case_conflicts(["a", "b"]) == []

