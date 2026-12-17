"""اختبارات luna_luhn_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_luhn_check import (
    brand_lengths,
    brand_of,
    check_digit,
    complete_number,
    digits_only,
    format_grouped,
    luhn_sum,
    luhn_valid,
    mask_number,
)


def test_digits_only():
    assert digits_only("4111-1111 1111 1111") == "4111111111111111"
    assert digits_only("abc") == ""


def test_luhn_valid():
    assert luhn_valid("4111111111111111") is True
    assert luhn_valid("5500005555555559") is True
    assert luhn_valid("4111111111111112") is False
    assert luhn_valid("0") is False


def test_luhn_valid_spaced():
    assert luhn_valid("4111 1111 1111 1111") is True


def test_luhn_sum():
    assert luhn_sum("7992739871") == 67


def test_luhn_sum_empty():
    try:
        luhn_sum("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_check_digit():
    assert check_digit("7992739871") == 3
    assert check_digit("411111111111111") == 1


def test_complete_number():
    assert complete_number("7992739871") == "79927398713"
    assert luhn_valid(complete_number("7992739871")) is True


def test_mask_number():
    assert mask_number("4111111111111111") == "************1111"
    assert mask_number("12345", visible=2) == "***45"
    assert mask_number("12", visible=5) == "**"


def test_brand_of():
    assert brand_of("4111111111111111") == "visa"
    assert brand_of("378282246310005") == "amex"
    assert brand_of("5555555555554444") == "mastercard"
    assert brand_of("6011111111111117") == "discover"
    assert brand_of("999999") is None
    assert brand_of("") is None


def test_brand_lengths():
    assert brand_lengths("visa") == (13, 16, 19)
    assert brand_lengths("amex") == (15,)
    assert brand_lengths("nope") is None


def test_format_grouped():
    out = format_grouped("4111111111111111")
    assert out == "4111-1111-1111-1111"


def test_format_grouped_remainder():
    out = format_grouped("123456", sizes=(2,))
    assert out == "12-34-56"
