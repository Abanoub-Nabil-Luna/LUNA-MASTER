"""اختبارات luna_field_mapper — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_field_mapper import (
    coerce_types,
    drop_fields,
    map_fields,
    pick_fields,
    project_table,
    rename_all,
)


def test_map_fields():
    assert map_fields({"a": 1, "b": 2}, {"a": "x"}) == {"x": 1, "b": 2}
    assert map_fields({}, {}) == {}


def test_pick_drop():
    record = {"a": 1, "b": 2, "c": 3}
    assert pick_fields(record, ["a", "c"]) == {"a": 1, "c": 3}
    assert pick_fields(record, ["z"]) == {}
    assert drop_fields(record, ["b"]) == {"a": 1, "c": 3}
    assert drop_fields(record, []) == record


def test_rename_all():
    out = rename_all([{"a": 1}], {"a": "b"})
    assert out == [{"b": 1}]


def test_coerce():
    record = coerce_types({"age": "30"}, {"age": int})
    assert record == {"age": 30}


def test_project():
    table = project_table([{"a": 1, "b": 2}], ["b", "a"])
    assert table == [[2, 1]]
    assert project_table([], ["a"]) == []
