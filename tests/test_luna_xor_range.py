"""اختبارات luna_xor_range — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_xor_range import (
    xor_mask_range,
    xor_neighbours,
    xor_pairs_bruteforce,
    xor_range,
    xor_upto,
)


def test_upto():
    assert xor_upto(0) == 0
    assert xor_upto(1) == 1
    assert xor_upto(2) == 3
    assert xor_upto(3) == 0
    assert xor_upto(4) == 4
    assert xor_upto(10) == 11


def test_range():
    assert xor_range(5, 8) == 12
    assert xor_range(3, 3) == 3
    assert xor_range(0, 3) == 0
    assert xor_range(2, 3) == 1


def test_bruteforce():
    assert xor_pairs_bruteforce([1, 2, 3], 3) == 2
    assert xor_pairs_bruteforce([5], 0) == 0
    assert xor_pairs_bruteforce([], 1) == 0


def test_neighbours():
    assert xor_neighbours([1, 2, 3]) == [2, 2, 1]
    assert xor_neighbours([7]) == [0]
    assert xor_neighbours([]) == []


def test_mask():
    assert xor_mask_range(0, 3) == 0b1111
    assert xor_mask_range(4, 7) == 0b11110000
    assert xor_mask_range(2, 2) == 0b100


def test_bad():
    try:
        xor_range(5, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        xor_mask_range(-1, 3)
        assert False, "expected ValueError"
    except ValueError:
        pass
