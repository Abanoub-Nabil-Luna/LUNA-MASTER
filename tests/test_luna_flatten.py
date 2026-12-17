"""اختبارات luna_flatten — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_flatten import (
    count_leaves,
    depth_of,
    flatten_dict,
    flatten_list,
    nested_delete,
    nested_get,
    nested_set,
    paths,
    unflatten_dict,
)


def test_flatten_list_full():
    assert flatten_list([1, [2, [3, [4]]], 5]) == [1, 2, 3, 4, 5]


def test_flatten_list_depth():
    assert flatten_list([1, [2, [3]]], depth=1) == [1, 2, [3]]


def test_flatten_list_empty():
    assert flatten_list([]) == []


def test_flatten_dict():
    data = {"a": 1, "b": {"c": 2, "d": {"e": 3}}}
    out = flatten_dict(data)
    assert out == {"a": 1, "b.c": 2, "b.d.e": 3}


def test_flatten_dict_custom_sep():
    out = flatten_dict({"a": {"b": 1}}, sep="/")
    assert out == {"a/b": 1}


def test_flatten_dict_empty_nested():
    assert flatten_dict({"a": {}}) == {"a": {}}


def test_unflatten_roundtrip():
    data = {"a": {"b": {"c": 1}}, "x": 2}
    flat = flatten_dict(data)
    assert unflatten_dict(flat) == data


def test_unflatten_conflict():
    try:
        unflatten_dict({"a": 1, "a.b": 2})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_nested_get():
    data = {"a": {"b": 5}}
    assert nested_get(data, "a.b") == 5
    assert nested_get(data, "a.z", default="x") == "x"
    assert nested_get(data, "missing.deep") is None


def test_nested_set_creates_path():
    data = {}
    nested_set(data, "a.b.c", 7)
    assert data == {"a": {"b": {"c": 7}}}


def test_nested_set_overwrites():
    data = {"a": {"b": 1}}
    nested_set(data, "a.b", 2)
    assert data["a"]["b"] == 2


def test_nested_delete():
    data = {"a": {"b": 1}}
    assert nested_delete(data, "a.b") is True
    assert data == {"a": {}}
    assert nested_delete(data, "a.b") is False


def test_paths():
    data = {"a": {"b": 1}, "c": 2}
    assert sorted(paths(data)) == ["a.b", "c"]


def test_depth_of():
    assert depth_of({"a": {"b": {"c": 1}}}) == 3
    assert depth_of([1, [2, [3]]]) == 3
    assert depth_of("x") == 0


def test_count_leaves():
    assert count_leaves({"a": 1, "b": {"c": 2, "d": 3}}) == 3
    assert count_leaves([1, [2, 3]]) == 3
