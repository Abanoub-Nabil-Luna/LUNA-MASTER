"""اختبارات luna_rotate_matrix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rotate_matrix import (
    flip_horizontal,
    flip_vertical,
    rotate_180,
    rotate_clockwise,
    rotate_counterclockwise,
    rotate_in_place,
    transpose,
)


def test_clockwise():
    matrix = [[1, 2], [3, 4]]
    assert rotate_clockwise(matrix) == [[3, 1], [4, 2]]
    assert rotate_clockwise([]) == []


def test_counterclockwise():
    matrix = [[1, 2], [3, 4]]
    assert rotate_counterclockwise(matrix) == [[2, 4], [1, 3]]


def test_in_place():
    matrix = [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
    ]
    rotated = rotate_in_place(matrix)
    assert rotated is matrix
    assert matrix == [
        [7, 4, 1],
        [8, 5, 2],
        [9, 6, 3],
    ]


def test_in_place_bad():
    try:
        rotate_in_place([[1, 2]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_transpose_flips():
    matrix = [[1, 2], [3, 4]]
    assert transpose(matrix) == [[1, 3], [2, 4]]
    assert flip_horizontal(matrix) == [[3, 4], [1, 2]]
    assert flip_vertical(matrix) == [[2, 1], [4, 3]]
    assert rotate_180(matrix) == [[4, 3], [2, 1]]
