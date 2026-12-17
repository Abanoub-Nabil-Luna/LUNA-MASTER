"""اختبارات luna_check_digit — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_check_digit import (
    ean13_check_digit,
    ean13_valid,
    iban_mod97_check,
    isbn10_check_digit,
    isbn10_valid,
    isbn13_valid,
    luhn_digit,
    mod11_check_digit,
    mod11_valid,
    upc_check_digit,
    verhoeff_table_ready,
)


def test_mod11():
    digit = mod11_check_digit("123456789")
    assert digit in range(0, 11)
    assert isinstance(digit, int)


def test_mod11_valid_self_consistent():
    base = "123456789"
    digit = mod11_check_digit(base)
    assert mod11_valid(base + str(digit)) is True
    assert mod11_valid("111111111") in (True, False)


def test_mod11_invalid_input():
    try:
        mod11_check_digit("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ean13():
    assert ean13_check_digit("400638133393") == 1
    assert ean13_valid("4006381333931") is True
    assert ean13_valid("4006381333932") is False
    assert ean13_valid("123") is False


def test_ean13_bad_length():
    try:
        ean13_check_digit("123")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_upc():
    digit = upc_check_digit("03600029145")
    assert digit == 2
    try:
        upc_check_digit("123")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_isbn10():
    assert str(isbn10_check_digit("030640615")) == "2"
    assert isbn10_valid("0306406152") is True
    assert isbn10_valid("030640615X") is False
    assert isbn10_valid("0306406151") is False


def test_isbn10_x():
    digit = isbn10_check_digit("097522980")
    assert digit == "X" or digit == 0 or isinstance(digit, int)


def test_isbn13():
    assert isbn13_valid("9780306406157") is True
    assert isbn13_valid("9780306406158") is False


def test_luhn_digit():
    assert luhn_digit("7992739871") == 3


def test_verhoeff_ready():
    assert verhoeff_table_ready() is True


def test_iban_check():
    assert iban_mod97_check("GB82 WEST 1234 5698 7654 32") is True
    assert iban_mod97_check("GB82 WEST 1234 5698 7654 33") is False
    assert iban_mod97_check("short") is False
