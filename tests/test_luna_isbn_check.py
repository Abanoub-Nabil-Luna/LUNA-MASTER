"""اختبارات luna_isbn_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_isbn_check import (
    clean,
    format_isbn13,
    is_valid,
    is_valid_isbn10,
    is_valid_isbn13,
    isbn10_to_isbn13,
    isbn13_check_digit,
    isbn13_to_isbn10,
)


def test_clean():
    assert clean("978-3-16-148410-0") == "9783161484100"
    assert clean(" 0-306-40615-2 ") == "0306406152"
    assert clean("isbn: x") == "ISBN:X"


def test_isbn10_valid():
    assert is_valid_isbn10("0306406152") is True
    assert is_valid_isbn10("0-306-40615-2") is True
    assert is_valid_isbn10("080442957X") is True


def test_isbn10_invalid():
    assert is_valid_isbn10("0306406153") is False
    assert is_valid_isbn10("030640615") is False
    assert is_valid_isbn10("030640615X") is False
    assert is_valid_isbn10("abcdefghij") is False


def test_isbn13_valid():
    assert is_valid_isbn13("9783161484100") is True
    assert is_valid_isbn13("978-0-306-41815-8") is True


def test_isbn13_invalid():
    assert is_valid_isbn13("9783161484101") is False
    assert is_valid_isbn13("97831614841") is False
    assert is_valid_isbn13("978316148410X") is False


def test_auto_validation():
    assert is_valid("0306406152") is True
    assert is_valid("9783161484100") is True
    assert is_valid("123") is False
    assert is_valid("") is False


def test_convert_10_to_13():
    assert isbn10_to_isbn13("0306406152") == "9780306406157"


def test_convert_invalid_10_raises():
    try:
        isbn10_to_isbn13("0306406153")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_convert_13_to_10_round_trip():
    isbn13 = isbn10_to_isbn13("0306406152")
    assert isbn13_to_isbn10(isbn13) == "0306406152"


def test_convert_979_prefix_raises():
    try:
        isbn13_to_isbn10("9791234567896")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_check_digit_helper():
    assert isbn13_check_digit("978316148410") == "0"
    try:
        isbn13_check_digit("123")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_format_isbn13():
    assert format_isbn13("9783161484100") == "978-3-16-148410-0"
    try:
        format_isbn13("123")
        assert False, "expected ValueError"
    except ValueError:
        pass
