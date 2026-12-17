"""اختبارات luna_hamming_dist — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hamming_dist import (
    hamming_ball,
    hamming_bits,
    hamming_distance,
    hamming_ratio,
    min_hamming_pair,
)


def test_distance():
    assert hamming_distance("karolin", "kathrin") == 3
    assert hamming_distance("1011101", "1001001") == 2
    assert hamming_distance("abc", "abc") == 0
    assert hamming_distance("", "") == 0


def test_distance_bad():
    try:
        hamming_distance("ab", "abc")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_ratio():
    assert hamming_ratio("abc", "abc") == 1.0
    assert hamming_ratio("abc", "xyz") == 0.0
    assert hamming_ratio("", "") == 1.0


def test_bits():
    assert hamming_bits(1, 4) == 2
    assert hamming_bits(0, 7) == 3
    assert hamming_bits(5, 5) == 0


def test_ball():
    assert hamming_ball(3, 0) == 1
    assert hamming_ball(3, 1) == 4
    assert hamming_ball(4, 2) == 11


def test_min_pair():
    assert min_hamming_pair(["abc", "abd", "abc"]) == 0
    assert min_hamming_pair(["000", "111"]) == 3
    assert min_hamming_pair(["0101", "0110", "0101"]) == 1
