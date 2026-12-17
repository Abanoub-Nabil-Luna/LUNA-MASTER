"""اختبارات luna_json_flatten — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_json_flatten import (
        flatten_json,
        json_type,
        leaf_count,
        unflatten_json,
)


def test_flatten_objects():
        out = flatten_json({"a": {"b": 1}})
        assert out == {"$.a.b": 1}


def test_flatten_arrays():
        out = flatten_json({"a": [10, 20]})
        assert out == {"$.a[0]": 10, "$.a[1]": 20}


def test_flatten_scalars():
        assert flatten_json(5) == {"$": 5}
        assert flatten_json("x") == {"$": "x"}


def test_flatten_empty():
        assert flatten_json({}) == {"$": {}}
        assert flatten_json([]) == {"$": []}


def test_unflatten_roundtrip():
        data = {"a": {"b": [1, {"c": 2}]}, "d": None}
        flat = flatten_json(data)
        assert unflatten_json(flat) == data


def test_json_type():
        assert json_type(None) == "null"
        assert json_type(True) == "boolean"
        assert json_type(3) == "number"
        assert json_type("s") == "string"
        assert json_type([]) == "array"
        assert json_type({}) == "object"


def test_leaf_count():
        assert leaf_count({"a": 1, "b": [2, 3]}) == 3
        assert leaf_count({}) == 1
        assert leaf_count(7) == 1
