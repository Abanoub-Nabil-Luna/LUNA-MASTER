"""اختبارات luna_roman_arabic — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_roman_arabic import (
    from_roman,
    is_valid_roman,
    roman_add,
    roman_subtract,
    to_roman,
)


def test_to_roman_basic():
    assert to_roman(1) == "I"
    assert to_roman(4) == "IV"
    assert to_roman(9) == "IX"
    assert to_roman(14) == "XIV"
    assert to_roman(1994) == "MCMXCIV"


def test_to_roman_range():
    try:
        to_roman(4000)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        to_roman(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_roman():
    assert from_roman("I") == 1
    assert from_roman("MCMXCIV") == 1994


def test_from_roman_malformed():
    try:
        from_roman("IIII")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_roman_invalid_symbol():
    try:
        from_roman("XYZ")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_valid():
    assert is_valid_roman("XLII") is True
    assert is_valid_roman("VV") is False


def test_roman_add():
    assert roman_add("X", "IV") == "XIV"


def test_roman_subtract():
    assert roman_subtract("XIV", "IV") == "X"


def test_roman_subtract_negative():
    try:
        roman_subtract("I", "II")
        assert False, "expected ValueError"
    except ValueError:
        pass
