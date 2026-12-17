"""اختبارات luna_binary_gap — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_binary_gap import (
    binary_gap,
    binary_gaps_all,
    bit_length_of,
    leading_zeros_bits,
    trailing_zeros,
)


def test_gap():
    assert binary_gap(9) == 2
    assert binary_gap(529) == 4
    assert binary_gap(20) == 1
    assert binary_gap(15) == 0
    assert binary_gap(32) == 0
    assert binary_gap(1) == 0
    assert binary_gap(0) == 0
    assert binary_gap(-5) == 0


def test_gaps_all():
    assert binary_gaps_all(529) == [4, 3]
    assert binary_gaps_all(9) == [2]
    assert binary_gaps_all(15) == []
    assert binary_gaps_all(0) == []


def test_trailing():
    assert trailing_zeros(8) == 3
    assert trailing_zeros(12) == 2
    assert trailing_zeros(7) == 0
    assert trailing_zeros(0) == 0


def test_leading():
    assert leading_zeros_bits(1, 8) == 7
    assert leading_zeros_bits(255, 8) == 0
    assert leading_zeros_bits(256, 8) == 0


def test_leading_bad():
    try:
        leading_zeros_bits(1, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_bit_length():
    assert bit_length_of(1) == 1
    assert bit_length_of(8) == 4
    assert bit_length_of(0) == 0
