"""اختبارات luna_diagonal_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_diagonal_sum import (
    anti_diagonal,
    diagonal_difference,
    diagonal_sum,
    diag_traverse,
    primary_diagonal,
)


def test_sum():
    matrix = [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
    ]
    assert diagonal_sum(matrix) == 25
    assert diagonal_sum([[7]]) == 7
    assert diagonal_sum([[1, 2], [3, 4]]) == 10


def test_diagonals():
    matrix = [
        [1, 2],
        [3, 4],
    ]
    assert primary_diagonal(matrix) == [1, 4]
    assert anti_diagonal(matrix) == [2, 3]


def test_difference():
    matrix = [
        [1, 2, 3],
        [4, 5, 6],
        [7, 8, 9],
    ]
    assert diagonal_difference(matrix) == 0
    assert diagonal_difference([[1, 2], [3, 5]]) == 1


def test_traverse():
    matrix = [[1, 2], [3, 4]]
    assert diag_traverse(matrix) == [1, 4, 2, 3]


def test_bad_shape():
    try:
        diagonal_sum([[1, 2, 3], [4, 5]])
        assert False, "expected ValueError"
    except ValueError:
        pass
