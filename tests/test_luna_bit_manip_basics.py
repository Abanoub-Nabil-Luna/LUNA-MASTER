"""اختبارات luna_bit_manip_basics — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bit_manip_basics import (
    bits_to_string,
    clear_bit,
    get_bit,
    is_power_of_two,
    set_bit,
    single_number,
    toggle_bit,
)


def test_set_get():
    value = set_bit(0, 3)
    assert value == 8
    assert get_bit(value, 3) == 1
    assert get_bit(value, 2) == 0


def test_clear_toggle():
    value = set_bit(0, 2)
    assert clear_bit(value, 2) == 0
    assert toggle_bit(value, 2) == 0
    assert toggle_bit(0, 2) == 4


def test_power_two():
    assert is_power_of_two(1) is True
    assert is_power_of_two(64) is True
    assert is_power_of_two(0) is False
    assert is_power_of_two(6) is False


def test_single_number():
    assert single_number([2, 3, 2]) == 3
    assert single_number([5]) == 5
    assert single_number([1, 1, 7, 7, 9]) == 9


def test_bits_string():
    assert bits_to_string(5) == "101"
    assert bits_to_string(5, width=8) == "00000101"
    try:
        bits_to_string(5, width=2)
        assert False
    except ValueError:
        pass


def test_negative_position():
    try:
        set_bit(1, -1)
        assert False
    except ValueError:
        pass
