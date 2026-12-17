"""اختبارات luna_json_query — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_json_query import (
    flatten,
    loads,
    has_path,
    parse_path,
    query,
    query_all,
    set_path,
)

DATA = {
    "user": {"name": "Luna", "tags": ["a", "b"]},
    "items": [
        {"id": 1, "price": 10.5},
        {"id": 2, "price": 7.25},
    ],
}


def test_parse_path_basic():
    assert parse_path("a.b") == ["a", "b"]
    assert parse_path(".a") == ["a"]
    assert parse_path("a") == ["a"]


def test_parse_path_indices_and_star():
    assert parse_path("items[0]") == ["items", 0]
    assert parse_path("items[*].id") == ["items", "*", "id"]
    assert parse_path("matrix[1][2]") == ["matrix", 1, 2]


def test_parse_path_negative_index():
    assert parse_path("items[-1]") == ["items", -1]


def test_parse_path_invalid_raises():
    try:
        parse_path("a[x]")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_query_nested():
    assert query(DATA, "user.name") == "Luna"
    assert query(DATA, "items[0].price") == 10.5
    assert query(DATA, "items[-1].id") == 2


def test_query_missing_returns_default():
    assert query(DATA, "user.missing", "dflt") == "dflt"
    assert query(DATA, "items[9].id") is None
    assert query(DATA, "", "root") == DATA


def test_query_all_with_star():
    assert query_all(DATA, "items[*].id") == [1, 2]
    assert query_all(DATA, "user.tags[*]") == ["a", "b"]
    assert query_all(DATA, "items[*].price") == [10.5, 7.25]


def test_has_path():
    assert has_path(DATA, "user.name") is True
    assert has_path(DATA, "user.missing") is False
    assert has_path({"k": None}, "k") is True


def test_set_path_creates_and_copies():
    out = set_path({"a": 1}, "b.c", 2)
    assert out == {"a": 1, "b": {"c": 2}}
    original = {"items": [{"id": 1}]}
    out = set_path(original, "items[1].id", 2)
    assert original == {"items": [{"id": 1}]}
    assert out["items"][1]["id"] == 2


def test_set_path_overwrites_existing():
    out = set_path({"user": {"name": "old"}}, "user.name", "new")
    assert out["user"]["name"] == "new"


def test_roundtrip_loads_dumps():
    from modules.core.luna_json_query import dumps, loads
    text = '{"الاسم": "لقاء", "قائمة": [1, 2]}'
    data = loads(text)
    assert data["الاسم"] == "لقاء"
    assert '"الاسم"' in dumps(data)
    assert dumps([1, 2], indent=2).count("\n") >= 2


def test_loads_invalid_raises_arabic():
    try:
        loads("{broken")
        assert False, "expected ValueError"
    except ValueError as exc:
        assert "غير صالح" in str(exc)


def test_flatten_nested():
    flat = flatten({"a": {"b": 1}, "c": [2, 3], "d": "x"})
    assert flat == {"a.b": 1, "c[0]": 2, "c[1]": 3, "d": "x"}


def test_flatten_scalar():
    assert flatten(5) == {"": 5}
    assert flatten("s") == {"": "s"}
