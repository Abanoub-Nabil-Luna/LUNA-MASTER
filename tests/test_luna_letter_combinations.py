"""اختبارات luna_letter_combinations — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_letter_combinations import (
    combinations_by_prefix,
    combinations_count,
    keypad_sum,
    letter_combinations,
)


def test_combinations():
    result = letter_combinations("23")
    assert result == ["ad", "ae", "af", "bd", "be", "bf", "cd", "ce", "cf"]
    assert letter_combinations("") == []
    assert letter_combinations("2") == ["a", "b", "c"]


def test_custom_mapping():
    mapping = {"1": "xy"}
    assert letter_combinations("11", mapping) == ["xx", "xy", "yx", "yy"]


def test_count():
    assert combinations_count("23") == 9
    assert combinations_count("777") == 64
    assert combinations_count("") == 0


def test_keypad_sum():
    assert keypad_sum("23") == 6
    assert keypad_sum("7") == 4
    assert keypad_sum("") == 0


def test_prefix():
    assert combinations_by_prefix("23", "a") == ["ad", "ae", "af"]
    assert combinations_by_prefix("2", "z") == []


def test_bad():
    try:
        letter_combinations("10")
        assert False, "expected ValueError"
    except ValueError:
        pass
