"""اختبارات luna_stirling_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stirling_number import (
    cycles_in_permutation,
    factorial_falls,
    signed_row,
    stirling_first_signed,
    stirling_first_unsigned,
    unsigned_row,
)


def test_unsigned():
    assert stirling_first_unsigned(3, 2) == 3
    assert stirling_first_unsigned(4, 2) == 11
    assert stirling_first_unsigned(0, 0) == 1
    assert stirling_first_unsigned(3, 0) == 0
    assert stirling_first_unsigned(2, 4) == 0


def test_signed():
    assert stirling_first_signed(3, 2) == -3
    assert stirling_first_signed(4, 2) == 11
    assert stirling_first_signed(0, 0) == 1


def test_rows():
    assert unsigned_row(3) == [0, 2, 3, 1]
    assert unsigned_row(4) == [0, 6, 11, 6, 1]
    assert signed_row(3) == [0, 2, -3, 1]
    assert unsigned_row(0) == [1]


def test_falls():
    assert factorial_falls(4) == [6]
    assert factorial_falls(0) == [1]


def test_cycles():
    assert cycles_in_permutation([2, 1, 3]) == 2
    assert cycles_in_permutation([1, 2, 3]) == 3
    assert cycles_in_permutation([2, 3, 1]) == 1
    assert cycles_in_permutation([]) == 0
