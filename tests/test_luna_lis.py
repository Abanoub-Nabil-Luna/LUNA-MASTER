"""اختبارات luna_lis — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_lis import (
        lds_length,
        lis_length,
        lis_sequence,
        longest_bitonic,
        min_removals_for_sorted,
)


def test_lis_length():
        assert lis_length([10, 9, 2, 5, 3, 7, 101, 18]) == 4
        assert lis_length([]) == 0
        assert lis_length([7]) == 1
        assert lis_length([2, 2, 2]) == 1


def test_lis_length_non_strict():
        assert lis_length([2, 2, 3], strict=False) == 3


def test_lis_sequence():
        out = lis_sequence([10, 9, 2, 5, 3, 7, 101, 18])
        assert out == [2, 3, 7, 18]


def test_lis_sequence_empty():
        assert lis_sequence([]) == []


def test_lds():
        assert lds_length([1, 5, 3, 2]) == 3


def test_min_removals():
        assert min_removals_for_sorted([4, 2, 3, 6, 10, 1, 12]) == 3
        assert min_removals_for_sorted([1, 2, 3]) == 0


def test_bitonic():
        assert longest_bitonic([1, 11, 2, 10, 4, 5, 2, 1]) == 6
        assert longest_bitonic([]) == 0
        assert longest_bitonic([5]) == 1
