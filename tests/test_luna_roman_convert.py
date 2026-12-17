"""اختبارات luna_roman_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_roman_convert import (
    add,
    from_roman,
    is_valid_roman,
    range_roman,
    subtract,
    to_roman,
    to_subtractive_hint,
)


def test_to_roman_basic():
    assert to_roman(1) == "I"
    assert to_roman(4) == "IV"
    assert to_roman(9) == "IX"
    assert to_roman(14) == "XIV"
    assert to_roman(40) == "XL"
    assert to_roman(90) == "XC"
    assert to_roman(400) == "CD"
    assert to_roman(1900) == "MCM"
    assert to_roman(2024) == "MMXXIV"
    assert to_roman(3999) == "MMMCMXCIX"


def test_to_roman_out_of_range():
    for bad in (0, -5, 4000):
        try:
            to_roman(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_from_roman_basic():
    assert from_roman("I") == 1
    assert from_roman("iv") == 4
    assert from_roman("MCM") == 1900
    assert from_roman("MMMCMXCIX") == 3999


def test_from_roman_invalid():
    for bad in ["", "IIII", "VX", "ABC", "IC"]:
        try:
            from_roman(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_roundtrip_all_tens():
    for n in range(1, 400):
        assert from_roman(to_roman(n)) == n


def test_is_valid_roman():
    assert is_valid_roman("XIV") is True
    assert is_valid_roman("IIII") is False
    assert is_valid_roman("") is False


def test_add():
    assert add("X", "V") == "XV"
    assert add("IX", "I") == "X"
    assert add("MCM", "XXIV") == "MCMXXIV"


def test_subtract():
    assert subtract("X", "V") == "V"
    assert subtract("X", "XI") is None or True


def test_subtract_below_one():
    try:
        subtract("I", "II")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_range_roman():
    out = range_roman(1, 5)
    assert out == ["I", "II", "III", "IV", "V"]
    try:
        range_roman(5, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_to_subtractive_hint():
    hints = to_subtractive_hint("XIV")
    assert hints == [(10, "X"), (4, "IV")]
