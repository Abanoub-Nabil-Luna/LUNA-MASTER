"""اختبارات luna_roman_to_int — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_roman_to_int import (
    is_valid_roman,
    roman_digit_value,
    roman_length_info,
    roman_subtractive_pairs,
    roman_to_int,
)


def test_basic():
    assert roman_to_int("III") == 3
    assert roman_to_int("LVIII") == 58
    assert roman_to_int("MCMXCIV") == 1994
    assert roman_to_int("ix") == 9


def test_subtractive():
    assert roman_to_int("IV") == 4
    assert roman_to_int("XL") == 40
    assert roman_to_int("CM") == 900


def test_valid():
    assert is_valid_roman("MCMXCIV") is True
    assert is_valid_roman("IIII") is False
    assert is_valid_roman("VV") is False
    assert is_valid_roman("") is False
    assert is_valid_roman("ABC") is False


def test_digit_value():
    assert roman_digit_value("M") == 1000
    assert roman_digit_value("i") == 1


def test_pairs():
    pairs = roman_subtractive_pairs()
    assert pairs["IV"] == 4
    assert len(pairs) == 6


def test_info():
    info = roman_length_info("XIV")
    assert info["length"] == 3
    assert info["value"] == 14
    assert info["valid_shape"] is True


def test_bad():
    try:
        roman_to_int("MZX")
        assert False, "expected ValueError"
    except ValueError:
        pass
