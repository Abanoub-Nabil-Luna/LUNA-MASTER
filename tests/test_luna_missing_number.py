"""اختبارات luna_missing_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_missing_number import (
    find_missing,
    find_missing_multiple,
    find_missing_sorted,
    find_missing_xor,
    missing_smallest_positive,
)


def test_missing():
    assert find_missing([3, 0, 1]) == 2
    assert find_missing([0, 1]) == 2
    assert find_missing([9, 6, 4, 2, 3, 5, 7, 0, 1]) == 8
    assert find_missing([]) == 0


def test_xor_agrees():
    samples = [[3, 0, 1], [0, 1], [1, 2], []]
    for sample in samples:
        assert find_missing(sample) == find_missing_xor(sample)


def test_sorted():
    assert find_missing_sorted([0, 1, 3]) == 2
    assert find_missing_sorted([1, 2, 3]) == 0
    assert find_missing_sorted([0, 1, 2]) == 3
    assert find_missing_sorted([]) == 0


def test_multiple():
    assert find_missing_multiple([0, 2, 5], 5) == [1, 3, 4]
    assert find_missing_multiple([], 2) == [0, 1, 2]
    assert find_missing_multiple([0, 1, 2], 2) == []


def test_smallest_positive():
    assert missing_smallest_positive([3, 4, -1, 1]) == 2
    assert missing_smallest_positive([1, 2, 0]) == 3
    assert missing_smallest_positive([7, 8, 9]) == 1
    assert missing_smallest_positive([]) == 1
