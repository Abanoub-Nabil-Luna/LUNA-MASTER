"""اختبارات luna_phone_e164 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_phone_e164 import (
    compare,
    country_of,
    digits_only,
    format_local,
    is_valid,
    mask,
    national_part,
    normalize,
)


def test_digits_only():
    assert digits_only("+20 (100) 123-4567") == "201001234567"
    assert digits_only("abc") == ""


def test_normalize_local_egypt():
    assert normalize("01001234567") == "+201001234567"
    assert normalize("1001234567") == "+201001234567"


def test_normalize_international():
    assert normalize("+201001234567") == "+201001234567"
    assert normalize("00201001234567") == "+201001234567"


def test_normalize_other_countries():
    assert normalize("0512345678", "SA") == "+966512345678"
    assert normalize("+14155552671", "US") == "+14155552671"


def test_normalize_wrong_country_code():
    try:
        normalize("+971501234567", "EG")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_normalize_bad_length():
    try:
        normalize("0100123456", "EG")
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        normalize("010012345678", "EG")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_normalize_empty_raises():
    try:
        normalize("", "EG")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_normalize_unknown_country():
    try:
        normalize("123", "XX")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_valid():
    assert is_valid("01001234567") is True
    assert is_valid("0100123456") is False
    assert is_valid("", "EG") is False


def test_country_of():
    assert country_of("+201001234567") == "EG"
    assert country_of("+14155552671") == "US"
    assert country_of("999") is None


def test_national_part_and_format():
    assert national_part("+201001234567") == "1001234567"
    assert format_local("+201001234567") == "10 01 23 45 67"


def test_mask():
    assert mask("+201001234567") == "*********4567"
    assert mask("+201001234567", visible=0) == "*************"


def test_compare_loose():
    assert compare("01001234567", "1001234567") is True
    assert compare("01001234567", "01001234568") is False
