"""اختبارات luna_move_zeroes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_move_zeroes import (
    compact_values,
    dedupe_adjacent,
    move_to_front,
    move_zeroes,
    partition_parity,
    rotate_pairs,
    sort_colors,
    swap_positions,
)


def test_move_zeroes():
    assert move_zeroes([0, 1, 0, 3, 12]) == [1, 3, 12, 0, 0]
    assert move_zeroes([0]) == [0]
    assert move_zeroes([]) == []
    assert move_zeroes([1]) == [1]


def test_move_to_front():
    assert move_to_front([1, "x", 2, "x"], "x") == ["x", "x", 1, 2]
    assert move_to_front([1, 2], 7) == [1, 2]


def test_partition_parity():
    assert partition_parity([3, 1, 2, 4]) == [2, 4, 3, 1]


def test_sort_colors():
    assert sort_colors([2, 0, 2, 1, 1, 0]) == [0, 0, 1, 1, 2, 2]
    assert sort_colors([]) == []
    assert sort_colors([1]) == [1]


def test_compact_values():
    assert compact_values([1, 2, 3, 4], [2, 4]) == [2, 4]


def test_dedupe_adjacent():
    assert dedupe_adjacent([1, 1, 2, 2, 2, 1]) == [1, 2, 1]
    assert dedupe_adjacent([]) == []


def test_swap_positions():
    assert swap_positions([1, 2, 3], 0, 2) == [3, 2, 1]


def test_swap_bad():
    try:
        swap_positions([1], 0, 5)
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_rotate_pairs():
    a, b = rotate_pairs([1, 2], [3, 4])
    assert a == [3, 4] and b == [1, 2]


def test_rotate_pairs_bad():
    try:
        rotate_pairs([1], [1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass
