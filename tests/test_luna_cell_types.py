"""اختبارات luna_cell_types — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cell_types import (
    cell_type,
    coerce_cell,
    coerce_row,
    type_map,
)


def test_types():
    assert cell_type(5) == "int"
    assert cell_type("5") == "int"
    assert cell_type("5.5") == "float"
    assert cell_type("true") == "bool"
    assert cell_type("") == "empty"
    assert cell_type(None) == "empty"
    assert cell_type("hello") == "text"


def test_coerce():
    assert coerce_cell("5") == 5
    assert coerce_cell("5.5") == 5.5
    assert coerce_cell("TRUE") is True
    assert coerce_cell("") is None
    assert coerce_cell("hi") == "hi"


def test_coerce_row():
    assert coerce_row(["1", "2.5", "true", "", "x"]) == [1, 2.5, True, None, "x"]


def test_type_map():
    assert type_map(["1", "x"]) == ["int", "text"]


def test_spaces():
    assert cell_type("  7  ") == "int"
    assert coerce_cell("  7  ") == 7
