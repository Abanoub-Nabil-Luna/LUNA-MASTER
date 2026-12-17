"""اختبارات luna_schema_check_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_schema_check_lite import (
    check_types,
    extra_fields,
    infer_types,
    missing_fields,
    schema_valid,
)


def test_types_ok():
    records = [{"age": 30}, {"age": 25, "name": "x"}]
    assert check_types(records, {"age": int, "name": str}) == []


def test_types_bad():
    records = [{"age": "thirty"}]
    errors = check_types(records, {"age": int})
    assert errors == [(0, "age", "type")]


def test_bool_is_not_int():
    errors = check_types([{"flag": True}], {"flag": int})
    assert errors == [(0, "flag", "type")]


def test_missing():
    issues = missing_fields([{"a": 1}, {"b": 2}], ["a"])
    assert issues == [(1, ("a",))]


def test_extra():
    issues = extra_fields([{"a": 1, "z": 9}], ["a"])
    assert issues == [(0, ("z",))]


def test_valid_and_infer():
    records = [{"n": 1, "s": "x"}, {"n": 2}]
    assert schema_valid(records, {"n": int, "s": str}, required=["n"]) is True
    assert schema_valid([{"n": "1"}], {"n": int}, required=["n"]) is False
    assert infer_types(records) == {"n": "int", "s": "str"}
