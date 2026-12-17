"""اختبارات luna_row_validate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_row_validate import (
    is_nonempty_text,
    is_positive_number,
    required_not_empty,
    rows_pass,
    validate_rows,
)


def test_checkers():
    assert required_not_empty(0) is True
    assert required_not_empty("") is False
    assert required_not_empty(None) is False
    assert is_positive_number(5) is True
    assert is_positive_number(-1) is False
    assert is_positive_number(True) is False
    assert is_nonempty_text(" x ") is True
    assert is_nonempty_text("  ") is False


def test_validate_row():
    rules = [("age", is_positive_number, "must be positive")]
    assert validate_row({"age": 5}, rules) == []
    assert validate_row({"age": -5}, rules) == ["age: must be positive"]
    assert validate_row({}, rules) == ["age: must be positive"]


def test_validate_rows():
    rules = [("name", is_nonempty_text, "required")]
    rows = [{"name": "a"}, {"name": ""}, {}]
    errors = validate_rows(rows, rules)
    assert 0 not in errors
    assert errors[1] == ["name: required"]
    assert errors[2] == ["name: required"]


def test_rows_pass():
    rules = [("n", is_positive_number, "pos")]
    assert rows_pass([{"n": 1}], rules) is True
    assert rows_pass([{"n": 0}], rules) is False

