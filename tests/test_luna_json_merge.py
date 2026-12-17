"""اختبارات luna_json_merge — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_json_merge import (
        conflicts_between,
        json_merge,
        merge_documents,
        patch_report,
)


def test_json_merge_deep():
        base = {"a": {"x": 1}, "b": 2}
        patch = {"a": {"y": 3}}
        assert json_merge(base, patch) == {"a": {"x": 1, "y": 3}, "b": 2}


def test_json_merge_replace():
        assert json_merge({"a": 1}, {"b": 2}, policy="replace") == {"b": 2}


def test_json_merge_keep():
        assert json_merge({"a": 1}, {"a": 9, "b": 2}, policy="keep") == {"a": 1, "b": 2}


def test_json_merge_bad_policy():
        try:
                json_merge({}, {}, policy="wrong")
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_merge_documents():
        out = merge_documents([{"a": 1}, {"b": 2}, {"a": 3}])
        assert out == {"a": 3, "b": 2}


def test_conflicts():
        assert conflicts_between({"x": 1, "y": 2}, {"x": 9}) == ["x"]
        assert conflicts_between({"x": 1}, {"z": 1}) == []


def test_patch_report():
        report = patch_report({"a": 1, "b": 2}, {"b": 3, "c": 4})
        assert report == {"added": ["c"], "updated": ["b"]}
