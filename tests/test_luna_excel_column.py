"""اختبارات luna_excel_column — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_excel_column import (
    cell_address,
    column_range,
    is_valid_column,
    letters_to_number,
    next_column,
    number_to_letters,
    parse_cell,
)


def test_number_to_letters():
    assert number_to_letters(1) == "A"
    assert number_to_letters(26) == "Z"
    assert number_to_letters(27) == "AA"
    assert number_to_letters(702) == "ZZ"
    assert number_to_letters(703) == "AAA"


def test_number_bad():
    try:
        number_to_letters(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_letters_to_number():
    assert letters_to_number("A") == 1
    assert letters_to_number("zz") == 702
    assert letters_to_number("AAA") == 703


def test_letters_bad():
    try:
        letters_to_number("A1")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_next_column():
    assert next_column("A") == "B"
    assert next_column("Z") == "AA"
    assert next_column("A", step=26) == "AA"


def test_column_range():
    assert column_range("A", "C") == ["A", "B", "C"]


def test_column_range_bad():
    try:
        column_range("C", "A")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_cell_address():
    assert cell_address(3, 2) == "B3"


def test_parse_cell():
    assert parse_cell("B3") == (3, 2)
    assert parse_cell("aa10") == (10, 27)


def test_parse_cell_bad():
    try:
        parse_cell("3B")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_valid_column():
    assert is_valid_column("AB") is True
    assert is_valid_column("A1") is False
    assert is_valid_column("") is False
