"""اختبارات luna_deep_merge — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_deep_merge import (
        apply_overrides,
        changed_values,
        deep_merge,
        diff_keys,
        flatten_overrides,
        merge_many,
)


def test_deep_merge_nested():
        base = {"a": {"x": 1, "y": 2}, "b": 1}
        override = {"a": {"y": 3, "z": 4}}
        assert deep_merge(base, override) == {"a": {"x": 1, "y": 3, "z": 4}, "b": 1}


def test_deep_merge_lists_extend():
        assert deep_merge({"l": [1]}, {"l": [2]}) == {"l": [1, 2]}


def test_deep_merge_lists_replace():
        assert deep_merge({"l": [1]}, {"l": [2]}, lists="replace") == {"l": [2]}


def test_deep_merge_bad_policy():
        try:
                deep_merge({}, {}, lists="nope")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_merge_many():
        out = merge_many([{"a": 1}, {"b": 2}, {"a": {"c": 3}}])
        assert out == {"a": {"c": 3}, "b": 2}


def test_diff_keys():
        out = diff_keys({"x": 1, "y": 2}, {"y": 3, "z": 4})
        assert out == {"only_a": ["x"], "only_b": ["z"]}


def test_changed_values():
        assert changed_values({"a": 1, "b": 2}, {"a": 9, "b": 2, "c": 3}) == ["a"]


def test_flatten_overrides():
        paths = flatten_overrides({"a": {"b": 1}}, {"a": {"b": 2}, "c": 5})
        assert sorted(paths) == [["a", "b"], ["c"]]


def test_apply_overrides():
        out = apply_overrides({"a": {"b": 1}}, [(["a", "b"], 9), (["c"], 7)])
        assert out == {"a": {"b": 9}, "c": 7}
