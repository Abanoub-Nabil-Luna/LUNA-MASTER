"""اختبارات luna_count_inversions — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_count_inversions import (
    count_inversions,
    count_inversions_bruteforce,
    inversion_pairs,
    is_sorted_ascending,
    local_inversions,
)


def test_count():
    assert count_inversions([2, 4, 1, 3, 5]) == 3
    assert count_inversions([5, 4, 3, 2, 1]) == 10
    assert count_inversions([]) == 0
    assert count_inversions([1]) == 0
    assert count_inversions([1, 2, 3]) == 0


def test_bruteforce_agrees():
    samples = [
        [3, 1, 2], [1, 3, 2, 4], [2, 2, 1], [9, 1, 8, 2, 7, 3],
    ]
    for sample in samples:
        assert count_inversions(list(sample)) == count_inversions_bruteforce(sample)


def test_sorted_check():
    assert is_sorted_ascending([1, 2, 2, 3]) is True
    assert is_sorted_ascending([1, 0]) is False
    assert is_sorted_ascending([]) is True


def test_pairs():
    assert inversion_pairs([3, 1, 2]) == [(0, 1), (0, 2)]
    assert inversion_pairs([1, 2], limit=1) == []


def test_local():
    assert local_inversions([1, 3, 2, 4]) == 1
    assert local_inversions([5, 4, 3]) == 2
    assert local_inversions([]) == 0
