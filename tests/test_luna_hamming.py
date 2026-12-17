"""اختبارات luna_hamming — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hamming import (
    binary_weight,
    bit_distance,
    hamming_distance,
    hamming_numbers,
    hamming_similarity,
    is_hamming_number,
    normalized_distance,
)


def test_hamming_distance():
    assert hamming_distance("karolin", "kathrin") == 3
    assert hamming_distance("1010", "1111") == 2
    assert hamming_distance("abc", "abc") == 0


def test_hamming_distance_bad():
    try:
        hamming_distance("abc", "ab")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_hamming_similarity():
    assert hamming_similarity("abc", "abc") == 1.0
    assert hamming_similarity("abc", "xyz") == 0.0
    assert hamming_similarity("", "") == 1.0


def test_bit_distance():
    assert bit_distance(0b1010, 0b1111) == 2
    assert bit_distance(5, 5) == 0


def test_binary_weight():
    assert binary_weight(7) == 3
    assert binary_weight(0) == 0


def test_hamming_numbers():
    assert hamming_numbers(10) == [1, 2, 3, 4, 5, 6, 8, 9, 10, 12]
    assert hamming_numbers(0) == []


def test_is_hamming_number():
    assert is_hamming_number(14) is True
    assert is_hamming_number(17) is False
    assert is_hamming_number(0) is False


def test_normalized_distance():
    assert normalized_distance("abc", "axc") == 1 / 3
    assert normalized_distance("abcd", "axc") == 0.5
