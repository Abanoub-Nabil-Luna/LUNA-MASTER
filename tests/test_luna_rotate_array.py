"""اختبارات luna_rotate_array — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rotate_array import (
    cycles_of_rotation,
    find_rotation_offset,
    is_rotation,
    rotate_2d_rows,
    rotate_in_blocks,
    rotate_left,
    rotate_right,
    rotate_until_max_first,
    stable_rotate_with_indices,
)


def test_rotate_right():
    assert rotate_right([1, 2, 3, 4], 1) == [4, 1, 2, 3]
    assert rotate_right([1, 2, 3, 4], 4) == [1, 2, 3, 4]
    assert rotate_right([1, 2, 3, 4], 0) == [1, 2, 3, 4]
    assert rotate_right([], 3) == []


def test_rotate_left():
    assert rotate_left([1, 2, 3, 4], 1) == [2, 3, 4, 1]
    assert rotate_left([1, 2], -1) == [2, 1]


def test_rotate_blocks():
    assert rotate_in_blocks([1, 2, 3, 4], 2, 1) == [2, 1, 4, 3]


def test_rotate_blocks_bad():
    try:
        rotate_in_blocks([1], 0, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_rotate_2d_rows():
    out = rotate_2d_rows([[1, 2, 3], [4, 5, 6]], 1)
    assert out == [[3, 1, 2], [6, 4, 5]]


def test_rotate_2d_ragged():
    try:
        rotate_2d_rows([[1, 2], [3]], 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_find_offset():
    assert find_rotation_offset([1, 2, 3], [3, 1, 2]) == 2
    assert find_rotation_offset([1, 2], [2, 1]) == 1
    assert find_rotation_offset([1, 2], [1, 3]) is None
    assert find_rotation_offset([], []) is None


def test_is_rotation():
    assert is_rotation([1, 2, 3], [2, 3, 1]) is True
    assert is_rotation([1, 2, 3], [3, 2, 1]) is False


def test_cycles():
    assert cycles_of_rotation(4, 1) == [[0, 1, 2, 3]]
    assert cycles_of_rotation(4, 2) == [[0, 2], [1, 3]]
    assert cycles_of_rotation(0, 1) == []


def test_rotate_until_max_first():
    assert rotate_until_max_first([1, 5, 3]) == [5, 3, 1]
    assert rotate_until_max_first([]) == []
    assert rotate_until_max_first([2]) == [2]


def test_stable_rotate():
    out = stable_rotate_with_indices([1, 2, 3], 1)
    assert out == [(0, 3), (1, 1), (2, 2)]
