"""اختبارات luna_list_rotate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_list_rotate import (
        cycle_start,
        interleave_halves,
        rotate_left,
        rotate_matrix_rows,
        rotate_right,
        rotate_to_front,
        split_at,
)


def test_rotate_left():
        assert rotate_left([1, 2, 3, 4], 1) == [2, 3, 4, 1]
        assert rotate_left([1, 2], 2) == [1, 2]
        assert rotate_left([], 3) == []


def test_rotate_right():
        assert rotate_right([1, 2, 3, 4], 1) == [4, 1, 2, 3]
        assert rotate_right([1, 2], 0) == [1, 2]


def test_split_at():
        assert split_at([1, 2, 3], 1) == ([1], [2, 3])
        assert split_at([], 0) == ([], [])


def test_split_bad():
        try:
                split_at([1], 5)
                assert False, "expected IndexError"
        except IndexError:
                pass


def test_rotate_to_front():
        assert rotate_to_front([3, 1, 2], 2) == [2, 3, 1]
        assert rotate_to_front([1], 9) is None


def test_interleave_halves():
        assert interleave_halves([1, 2, 3, 4]) == [1, 3, 2, 4]
        assert interleave_halves([1, 2, 3]) == [1, 3, 2]


def test_rotate_matrix_rows():
        assert rotate_matrix_rows([[1, 2, 3], [4, 5, 6]], 1) == [[3, 1, 2], [6, 4, 5]]


def test_cycle_start():
        assert cycle_start([1, 2, 3]) == 0
        assert cycle_start([2, 3, 1]) == 2
        assert cycle_start([]) == 0
