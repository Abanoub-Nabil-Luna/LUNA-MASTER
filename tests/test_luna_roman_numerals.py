"""اختبارات luna_roman_numerals — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_roman_numerals import add, compare, decrement, from_roman, increment, is_valid, roman_range, to_roman


def test_to_roman_known():
    assert to_roman(1) == "I"
    assert to_roman(4) == "IV"
    assert to_roman(9) == "IX"
    assert to_roman(14) == "XIV"
    assert to_roman(40) == "XL"
    assert to_roman(90) == "XC"
    assert to_roman(400) == "CD"
    assert to_roman(900) == "CM"
    assert to_roman(1994) == "MCMXCIV"
    assert to_roman(3999) == "MMMCMXCIX"


def test_to_roman_range_error():
    for bad in [0, -5, 4000]:
        try:
            to_roman(bad)
            assert False, "expected ValueError for " + str(bad)
        except ValueError:
            pass


def test_from_roman_known():
    assert from_roman("I") == 1
    assert from_roman("mcmxciv") == 1994
    assert from_roman("MMMCMXCIX") == 3999


def test_from_roman_invalid_pairs():
    for bad in ["IIII", "VV", "IC", "XM", "IL"]:
        try:
            from_roman(bad)
            assert False, "expected ValueError for " + bad
        except ValueError:
            pass


def test_from_roman_invalid_char():
    try:
        from_roman("ABC")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_roman_empty():
    try:
        from_roman("")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_round_trip_all_sample():
    for n in [1, 2, 3, 4, 5, 9, 10, 38, 49, 99, 499, 999, 1000, 2026, 3999]:
        assert from_roman(to_roman(n)) == n


def test_is_valid():
    assert is_valid("X") is True
    assert is_valid("IIII") is False
    assert is_valid("") is False
    assert is_valid("hello") is False


def test_increment_decrement():
    assert increment("IV") == "V"
    assert increment("IX") == "X"
    assert decrement("V") == "IV"
    assert decrement("X") == "IX"
    try:
        decrement("I")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_roman_range():
    assert roman_range(1, 5) == ["I", "II", "III", "IV", "V"]
    assert roman_range("X", "XII") == ["X", "XI", "XII"]


def test_add_and_compare():
    assert add("XII", "VIII") == "XX"
    assert compare("X", "V") == 1
    assert compare("V", "X") == -1
    assert compare("X", "X") == 0
