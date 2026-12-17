"""اختبارات luna_dict_diff — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dict_diff import (
    changed_only,
    dict_diff,
    diff_summary,
    same_keys,
    values_equal,
)


def test_diff():
    diff = dict_diff({"a": 1, "b": 2}, {"b": 3, "c": 4})
    assert diff == {"added": ["c"], "removed": ["a"], "changed": ["b"]}


def test_no_diff():
    diff = dict_diff({"a": 1}, {"a": 1})
    assert diff == {"added": [], "removed": [], "changed": []}


def test_same_keys():
    assert same_keys({"a": 1}, {"a": 9}) is True
    assert same_keys({"a": 1}, {"b": 1}) is False


def test_values_equal():
    assert values_equal({"x": 1, "y": 2}, {"x": 1, "y": 9}, ["x"]) is True
    assert values_equal({"x": 1}, {"x": 2}, ["x"]) is False


def test_changed_only():
    assert changed_only({"a": 1, "b": 2}, {"a": 1, "b": 5}) == {"b": 5}


def test_summary():
    summary = diff_summary({"a": 1}, {"b": 2})
    assert summary == {"added_count": 1, "removed_count": 1, "changed_count": 0}
