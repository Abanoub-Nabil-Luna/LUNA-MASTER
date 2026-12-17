"""اختبارات luna_xor_singles — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_xor_singles import (
    missing_two,
    one_unique,
    two_unique,
    xor_all_pairs,
    xor_prefix_sum,
)


def test_two_unique():
    assert two_unique([1, 2, 1, 3, 2, 5]) == [3, 5]
    assert two_unique([4, 4, 7]) == [0, 7]
    assert two_unique([1, 9]) == [1, 9]


def test_one_unique():
    assert one_unique([2, 2, 1]) == 1
    assert one_unique([4, 1, 2, 1, 2]) == 4
    assert one_unique([7]) == 7


def test_xor_pairs():
    assert xor_all_pairs([1, 2]) == 3
    assert xor_all_pairs([1, 2, 3]) == 6
    assert xor_all_pairs([5]) == 0
    assert xor_all_pairs([]) == 0


def test_prefix():
    assert xor_prefix_sum([1, 3, 4, 8], [(0, 1), (1, 3)]) == [2, 15]
    assert xor_prefix_sum([5], [(0, 0)]) == [5]


def test_prefix_bad():
    try:
        xor_prefix_sum([1], [(0, 3)])
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_missing_two():
    assert missing_two([1, 2, 5], 5) == [3, 4]
    assert missing_two([], 2) == [1, 2]
    assert missing_two([1], 3) == [2, 3]
