"""اختبارات luna_bit_rotate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bit_rotate import (
    bit_mask,
    lowest_set_bit,
    reverse_bits,
    rotate_left,
    rotate_right,
    swap_nibbles,
)


def test_rotate_left():
    assert rotate_left(0b101, 1, 5) == 0b1010
    assert rotate_left(1, 4, 8) == 16
    assert rotate_left(1, 8, 8) == 1
    assert rotate_left(0b1100, 2, 4) == 0b0011


def test_rotate_right():
    assert rotate_right(0b101, 1, 5) == 0b1010
    assert rotate_right(16, 4, 8) == 1
    assert rotate_right(0b0011, 2, 4) == 0b1100


def test_reverse():
    assert reverse_bits(0b101, 3) == 0b101
    assert reverse_bits(0b110, 3) == 0b011
    assert reverse_bits(1, 8) == 128


def test_round_trip():
    for value in (1, 5, 200, 255):
        assert rotate_right(rotate_left(value, 3, 8), 3, 8) == value


def test_swap():
    assert swap_nibbles(0xAB) == 0xBA
    assert swap_nibbles(0x12) == 0x21


def test_mask_low():
    assert bit_mask(4) == 15
    assert bit_mask(0) == 0
    assert lowest_set_bit(12) == 4
    assert lowest_set_bit(7) == 1
    assert lowest_set_bit(0) == 0


def test_bad():
    try:
        rotate_left(256, 1, 8)
        assert False, "expected ValueError"
    except ValueError:
        pass
