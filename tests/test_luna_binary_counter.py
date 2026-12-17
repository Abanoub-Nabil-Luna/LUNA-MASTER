"""اختبارات luna_binary_counter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_binary_counter import (
    count_leading_zeros,
    from_binary_padded,
    get_bit,
    is_power_of_two,
    next_power_of_two,
    popcount,
    set_bit,
    to_binary_padded,
    toggle_bit,
)


def test_to_binary_padded():
    assert to_binary_padded(5) == "00000101"
    assert to_binary_padded(5, 4) == "0101"


def test_to_binary_padded_overflow():
    try:
        to_binary_padded(16, 4)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_from_binary_padded():
    assert from_binary_padded("00000101") == 5
    assert from_binary_padded("11111111") == 255


def test_from_binary_invalid():
    try:
        from_binary_padded("102")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bits_roundtrip():
    for value in (0, 1, 5, 128, 255):
        assert from_binary_padded(to_binary_padded(value)) == value


def test_toggle_set_get():
    value = set_bit(0, 3, 1)
    assert get_bit(value, 3) == 1
    assert toggle_bit(value, 3) == 0
    assert toggle_bit(0, 0) == 1


def test_set_bit_negative_position():
    try:
        set_bit(0, -1, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_popcount():
    assert popcount(0) == 0
    assert popcount(7) == 3
    assert popcount(255) == 8


def test_next_power_of_two():
    assert next_power_of_two(0) == 1
    assert next_power_of_two(5) == 8
    assert next_power_of_two(8) == 8


def test_is_power_of_two():
    assert is_power_of_two(64) is True
    assert is_power_of_two(0) is False
    assert is_power_of_two(6) is False


def test_leading_zeros():
    assert count_leading_zeros(1, 8) == 7
    assert count_leading_zeros(255, 8) == 0
