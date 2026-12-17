"""اختبارات luna_json_patch — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_json_patch import apply_op, apply_patch, diff, get, parse_pointer


def test_parse_pointer():
    assert parse_pointer("/a/b/c") == ["a", "b", "c"]
    assert parse_pointer("") == []
    assert parse_pointer("/a~1b/c~0d") == ["a/b", "c~d"]


def test_parse_pointer_invalid():
    try:
        parse_pointer("a/b")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_get_nested():
    doc = {"a": {"b": [1, 2, 3]}}
    assert get(doc, "/a/b/1") == 2


def test_get_missing():
    try:
        get({"a": 1}, "/z")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_add_operation():
    doc = apply_op({}, {"op": "add", "path": "/x", "value": 5})
    assert doc == {"x": 5}


def test_add_nested_creates():
    doc = apply_op({}, {"op": "add", "path": "/a/b", "value": 1})
    assert doc == {"a": {"b": 1}}


def test_remove_operation():
    doc = apply_op({"x": 1, "y": 2}, {"op": "remove", "path": "/x"})
    assert doc == {"y": 2}


def test_remove_missing():
    try:
        apply_op({}, {"op": "remove", "path": "/x"})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_replace_operation():
    doc = apply_op({"x": 1}, {"op": "replace", "path": "/x", "value": 9})
    assert doc == {"x": 9}


def test_replace_missing_fails():
    try:
        apply_op({}, {"op": "replace", "path": "/x", "value": 1})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_move_operation():
    doc = apply_op({"a": 1}, {"op": "move", "from": "/a", "path": "/b"})
    assert doc == {"b": 1}


def test_copy_operation():
    doc = apply_op({"a": {"x": 1}}, {"op": "copy", "from": "/a", "path": "/b"})
    assert doc == {"a": {"x": 1}, "b": {"x": 1}}


def test_test_operation():
    apply_op({"x": 1}, {"op": "test", "path": "/x", "value": 1})
    try:
        apply_op({"x": 1}, {"op": "test", "path": "/x", "value": 2})
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_apply_patch_sequence():
    ops = [
        {"op": "add", "path": "/name", "value": "لونا"},
        {"op": "add", "path": "/score", "value": 10},
        {"op": "replace", "path": "/score", "value": 20},
    ]
    doc, report = apply_patch({}, ops)
    assert doc == {"name": "لونا", "score": 20}
    assert report["error"] is None
    assert report["applied"] == 3


def test_apply_patch_stops_on_error():
    ops = [
        {"op": "add", "path": "/a", "value": 1},
        {"op": "remove", "path": "/ghost"},
    ]
    doc, report = apply_patch({}, ops)
    assert report["error"] is not None
    assert report["applied"] == 1


def test_diff_dict():
    ops = diff({"a": 1, "b": 2}, {"a": 1, "b": 3, "c": 4})
    kinds = {(op["op"], op["path"]) for op in ops}
    assert ("replace", "/b") in kinds
    assert ("add", "/c") in kinds


def test_diff_list():
    ops = diff([1, 2, 3], [1, 9, 3, 4])
    assert any(op["op"] == "replace" and op["path"] == "/1" for op in ops)
    assert any(op["op"] == "add" and op["path"] == "/3" for op in ops)


def test_diff_scalars():
    ops = diff(1, 2)
    assert ops == [{"op": "replace", "path": "/", "value": 2}]


def test_diff_then_patch_roundtrip():
    old = {"list": [1, 2], "map": {"x": 1}}
    new = {"list": [1, 5], "map": {"x": 2, "y": 3}}
    ops = diff(old, new)
    patched, report = apply_patch(old, ops)
    assert report["error"] is None
    assert patched == new
