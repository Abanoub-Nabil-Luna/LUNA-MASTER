"""اختبارات luna_dict_flatten — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dict_flatten import (
        depth_of,
        flatten,
        get_path,
        paths_of,
        roundtrip,
        set_path,
        unflatten,
)


def test_flatten_basic():
        assert flatten({"a": {"b": 1}, "c": 2}) == {"a.b": 1, "c": 2}


def test_flatten_custom_separator():
        assert flatten({"a": {"b": 1}}, separator="/") == {"a/b": 1}


def test_flatten_empty_nested():
        assert flatten({"a": {}}) == {"a": {}}


def test_unflatten():
        assert unflatten({"a.b": 1, "c": 2}) == {"a": {"b": 1}, "c": 2}


def test_unflatten_collision():
        try:
                unflatten({"a": 1, "a.b": 2})
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_roundtrip():
        data = {"a": {"b": {"c": 1}}, "d": 2}
        assert roundtrip(data) == data


def test_depth_of():
        assert depth_of({"a": {"b": {"c": 1}}}) == 3
        assert depth_of({}) == 0
        assert depth_of({"a": 1}) == 1


def test_paths_of():
        assert paths_of({"a": {"b": 1}, "c": 2}) == [["a", "b"], ["c"]]


def test_get_path():
        assert get_path({"a": {"b": 1}}, ["a", "b"]) == 1
        assert get_path({"a": 1}, ["x"], default=0) == 0


def test_set_path():
        data = set_path({}, ["a", "b"], 5)
        assert data == {"a": {"b": 5}}
