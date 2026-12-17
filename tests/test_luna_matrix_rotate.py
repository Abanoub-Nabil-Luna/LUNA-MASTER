"""اختبارات luna_matrix_rotate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_matrix_rotate import (
    borders,
    diagonal_order,
    flip_horizontal,
    flip_vertical,
    is_rotation_of,
    rotate,
    rotate_180,
    rotate_90_ccw,
    rotate_90_cw,
    spiral_order,
    sub_matrix,
    transpose,
)


M = [[1, 2], [3, 4]]


def test_rotate_90_cw():
    assert rotate_90_cw(M) == [[3, 1], [4, 2]]


def test_rotate_90_ccw():
    assert rotate_90_ccw(M) == [[2, 4], [1, 3]]


def test_rotate_180():
    assert rotate_180(M) == [[4, 3], [2, 1]]


def test_rotate_times():
    assert rotate(M, 1) == rotate_90_cw(M)
    assert rotate(M, 2) == rotate_180(M)
    assert rotate(M, 4) == M
    assert rotate(M, 5) == rotate_90_cw(M)


def test_flip_horizontal():
    assert flip_horizontal(M) == [[2, 1], [4, 3]]


def test_flip_vertical():
    assert flip_vertical(M) == [[3, 4], [1, 2]]


def test_transpose():
    assert transpose(M) == [[1, 3], [2, 4]]


def test_transpose_rect():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_spiral():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert spiral_order(grid) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert spiral_order([[1]]) == [1]
    assert spiral_order([[1, 2]]) == [1, 2]


def test_diagonal_order():
    grid = [[1, 2], [3, 4]]
    out = diagonal_order(grid)
    assert out[0] == [1]


def test_sub_matrix():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert sub_matrix(grid, 0, 1, 1, 2) == [[2, 3], [5, 6]]


def test_sub_matrix_bad():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    try:
        sub_matrix(grid, 0, 9, 0, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_borders():
    grid = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]
    assert borders(grid) == [1, 2, 3, 6, 9, 8, 7, 4]
    assert borders([[1, 2]]) == [1, 2]
    assert borders([[1], [2]]) == [1, 2]


def test_is_rotation_of():
    assert is_rotation_of(M, rotate_90_cw(M)) is True
    assert is_rotation_of(M, [[9, 9], [9, 9]]) is False


def test_validate_ragged():
    try:
        rotate_90_cw([[1, 2], [3]])
        assert False, "expected ValueError"
    except ValueError:
        pass
