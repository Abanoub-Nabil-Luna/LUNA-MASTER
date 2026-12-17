"""اختبارات luna_int_to_roman — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_int_to_roman import (
    biggest_representable,
    int_to_roman,
    is_canonical,
    roman_digit_count,
    roman_length,
    roman_range,
)


def test_basic():
    assert int_to_roman(3) == "III"
    assert int_to_roman(58) == "LVIII"
    assert int_to_roman(1994) == "MCMXCIV"
    assert int_to_roman(9) == "IX"


def test_round_trip():
    for number in (1, 4, 9, 40, 90, 400, 900, 3999):
        from modules.core.luna_roman_to_int import roman_to_int
        assert roman_to_int(int_to_roman(number)) == number


def test_length():
    assert roman_length(8) == 4
    assert roman_length(1000) == 1
    assert biggest_representable() == 3999


def test_digit_count():
    assert roman_digit_count(3888, "I") == 3
    assert roman_digit_count(3888, "M") == 3


def test_canonical():
    assert is_canonical("MCMXCIV") is True
    assert is_canonical("IIII") is False
    assert is_canonical("IIIIII") is False


def test_range():
    assert roman_range(1, 3) == ["I", "II", "III"]
    try:
        roman_range(3, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bad():
    try:
        int_to_roman(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        int_to_roman(4000)
        assert False, "expected ValueError"
    except ValueError:
        pass
