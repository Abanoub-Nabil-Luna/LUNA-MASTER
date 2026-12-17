"""اختبارات luna_flatten_json_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_flatten_json_lite import (
    count_leaves,
    depth_of,
    flatten_depth,
    flatten_dict,
    unflatten_dict,
)


def test_flatten():
    data = {"a": 1, "b": {"c": 2, "d": {"e": 3}}}
    flat = flatten_dict(data)
    assert flat == {"a": 1, "b.c": 2, "b.d.e": 3}


def test_flatten_list():
    data = {"a": [1, 2]}
    assert flatten_dict(data) == {"a.0": 1, "a.1": 2}


def test_custom_separator():
    flat = flatten_dict({"a": {"b": 1}}, separator="/")
    assert flat == {"a/b": 1}


def test_round_trip():
    data = {"a": {"b": 1}, "c": 2}
    assert unflatten_dict(flatten_dict(data)) == data


def test_depth_flatten():
    data = {"a": {"b": {"c": 1}}}
    assert flatten_depth(data, 1) == {"a.b": {"c": 1}}
    assert flatten_depth(data, 2) == {"a.b.c": 1}


def test_depth_counts():
    assert depth_of({"a": {"b": 1}}) == 3
    assert depth_of(5) == 0
    assert count_leaves({"a": 1, "b": [2, 3]}) == 3
