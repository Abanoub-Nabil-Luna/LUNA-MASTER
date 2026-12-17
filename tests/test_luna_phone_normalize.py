"""اختبارات luna_phone_normalize — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_phone_normalize import (
    format_grouped,
    is_egypt_mobile,
    mask,
    normalize,
    operator_of,
    split_country,
    strip_noise,
    to_local_egypt,
)


def test_strip_noise():
    assert strip_noise("+20 10-1234 5678") == "+201012345678"
    assert strip_noise("(011) 2233") == "0112233"
    assert strip_noise("abc") == ""


def test_normalize_plus_kept():
    assert normalize("+20101234567") == "+20101234567"


def test_normalize_local_egypt():
    assert normalize("01012345678") == "+2001012345678"


def test_normalize_with_country_prefix():
    assert normalize("201012345678") == "+201012345678"


def test_normalize_empty():
    try:
        normalize("  ")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_split_country():
    code, iso, rest = split_country("+20101234567")
    assert code == "20" and iso == "EG" and rest == "101234567"
    code2, iso2, rest2 = split_country("+12025550123")
    assert code2 == "1" and iso2 == "US" and rest2 == "2025550123"


def test_to_local_egypt():
    assert to_local_egypt("+20101234567") == "0101234567"
    assert to_local_egypt("20101234567") == "0101234567"


def test_to_local_egypt_non_eg():
    try:
        to_local_egypt("+12025550123")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_egypt_mobile():
    assert is_egypt_mobile("+20101234567") is True
    assert is_egypt_mobile("+20151234567") is True
    assert is_egypt_mobile("+20227354321") is False
    assert is_egypt_mobile("+12025550123") is False


def test_operator_of():
    assert operator_of("+20101234567") == "vodafone"
    assert operator_of("+20111234567") == "etisalat"
    assert operator_of("+20121234567") == "orange"
    assert operator_of("+20151234567") == "we"
    assert operator_of("+20227354321") is None


def test_mask():
    assert mask("+20101234567", 3).endswith("567")
    assert mask("+20101234567", 3).startswith("*")


def test_format_grouped():
    out = format_grouped("+20101234567")
    assert out.startswith("20-101-234-")
    try:
        format_grouped("123")
        assert False, "expected ValueError"
    except ValueError:
        pass
