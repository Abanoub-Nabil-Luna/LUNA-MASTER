"""اختبارات luna_reorder_list_alt — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_reorder_list_alt import (
    interleave,
    move_odds_front,
    reorder_half_swap,
    reverse_in_groups,
    rotate_k_alt,
    zigzag_order,
)


def test_interleave():
    assert interleave([1, 3], [2, 4]) == [1, 2, 3, 4]
    assert interleave([1, 2, 3], [9]) == [1, 9, 2, 3]
    assert interleave([], [1]) == [1]


def test_half_swap():
    assert reorder_half_swap([1, 2, 3, 4]) == [1, 4, 2, 3]
    assert reorder_half_swap([]) == []
    assert reorder_half_swap([7]) == [7]


def test_odds_front():
    assert move_odds_front([1, 2, 3, 4, 5]) == [1, 3, 5, 2, 4]
    assert move_odds_front([2, 4]) == [2, 4]


def test_rotate():
    assert rotate_k_alt([1, 2, 3, 4, 5], 2) == [4, 5, 1, 2, 3]
    assert rotate_k_alt([1, 2], 5) == [1, 2]
    assert rotate_k_alt([], 3) == []


def test_zigzag():
    assert zigzag_order([1, 2, 3, 4]) == [1, 4, 2, 3]
    assert zigzag_order([5]) == [5]


def test_groups():
    assert reverse_in_groups([1, 2, 3, 4, 5], 2) == [2, 1, 4, 3, 5]
    try:
        reverse_in_groups([1], 0)
        assert False
    except ValueError:
        pass
