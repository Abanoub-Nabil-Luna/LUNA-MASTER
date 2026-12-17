"""اختبارات luna_luhn — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_luhn import (
    card_brand,
    complete,
    compute_check_digit,
    digits_only,
    format_groups,
    is_valid,
    luhn_checksum,
    luhn_valid_lengths,
    mask,
)


def test_digits_only():
    assert digits_only("4532 0151-1283.0366") == "4532015112830366"
    assert digits_only("") == ""
    assert digits_only("abc") == ""


def test_valid_examples():
    assert is_valid("4532015112830366") is True
    assert is_valid("4532 0151 1283 0366") is True
    assert is_valid("79927398713") is True


def test_invalid_examples():
    assert is_valid("4532015112830367") is False
    assert is_valid("79927398714") is False
    assert is_valid("1") is False
    assert is_valid("") is False


def test_checksum_value():
    assert luhn_checksum("79927398713") % 10 == 0
    assert luhn_checksum("79927398714") % 10 != 0


def test_compute_check_digit():
    assert compute_check_digit("7992739871") == "3"
    assert compute_check_digit("453201511283036") == "6"


def test_complete_round_trip():
    completed = complete("7992739871")
    assert completed == "79927398713"
    assert is_valid(completed) is True


def test_complete_empty_raises():
    try:
        complete("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_mask():
    assert mask("4532015112830366") == "************0366"
    assert mask("4532015112830366", visible_last=6) == "**********830366"
    assert mask("123", visible_last=4) == "***"
    assert mask("1234", visible_last=4) == "1234"
    assert mask("4532015112830366", char="#") == "############0366"


def test_mask_invalid_visible():
    try:
        mask("1234", visible_last=-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_card_brand():
    assert card_brand("4532015112830366") == "visa"
    assert card_brand("5500005555555559") == "mastercard"
    assert card_brand("378282246310005") == "amex"
    assert card_brand("6011111111111117") == "discover"
    assert card_brand("1234567890123456") == "unknown"


def test_valid_lengths():
    assert luhn_valid_lengths("4532015112830366", [13, 16, 19]) is True
    assert luhn_valid_lengths("4532015112830366", [19]) is False
    assert luhn_valid_lengths("79927398713", [11]) is True


def test_format_groups():
    assert format_groups("4532015112830366") == "4532 0151 1283 0366"
    assert format_groups("1234567", size=3, sep="-") == "123-456-7"


def test_format_groups_invalid_size():
    try:
        format_groups("123", size=0)
        assert False, "expected ValueError"
    except ValueError:
        pass
