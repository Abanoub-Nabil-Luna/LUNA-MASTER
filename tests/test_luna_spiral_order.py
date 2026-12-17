"""اختبارات luna_spiral_order — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_spiral_order import (
    anti_diagonal_order,
    spiral_fill,
    spiral_layers,
    spiral_order,
)


def test_spiral():
    matrix = [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
    ]
    assert spiral_order(matrix) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert spiral_order([[1, 2], [3, 4]]) == [1, 2, 4, 3]
    assert spiral_order([]) == []
    assert spiral_order([[]]) == []
    assert spiral_order([[7]]) == [7]


def test_rect():
    matrix = [
        [1, 2, 3],
        [4, 5, 6],
    ]
    assert spiral_order(matrix) == [1, 2, 3, 6, 5, 4]


def test_layers():
    matrix = [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
    ]
    layers = spiral_layers(matrix)
    assert [1, 2, 3] in layers
    assert [9, 8, 7] in layers
    assert spiral_layers([]) == []


def test_fill():
    filled = spiral_fill(3, 3)
    assert filled[0] == [1, 2, 3]
    assert filled[1][2] == 6
    assert filled[2] == [7, 8, 9]
    assert spiral_fill(0, 3) == []
    single = spiral_fill(1, 1, start=10)
    assert single == [[10]]


def test_anti_diag():
    matrix = [
        [1, 2],
        [3, 4],
    ]
    assert anti_diagonal_order(matrix) == [[1], [2, 3], [4]]
    assert anti_diagonal_order([]) == []
