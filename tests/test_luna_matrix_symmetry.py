"""اختبارات luna_matrix_symmetry — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_matrix_symmetry import (
    is_diagonal,
    is_identity,
    is_skew_symmetric,
    is_square,
    is_symmetric,
    trace,
    transpose,
)


def test_square():
    assert is_square([[1, 2], [3, 4]]) is True
    assert is_square([[1, 2, 3]]) is False
    assert is_square([]) is False


def test_symmetric():
    assert is_symmetric([[1, 2], [2, 1]]) is True
    assert is_symmetric([[1, 2], [3, 4]]) is False


def test_skew():
    assert is_skew_symmetric([[0, 1], [-1, 0]]) is True
    assert is_skew_symmetric([[1, 0], [0, 1]]) is False


def test_diagonal_identity():
    assert is_diagonal([[5, 0], [0, 3]]) is True
    assert is_diagonal([[1, 1], [0, 1]]) is False
    assert is_identity([[1, 0], [0, 1]]) is True
    assert is_identity([[2, 0], [0, 1]]) is False


def test_transpose():
    assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]
    assert transpose([]) == []


def test_trace():
    assert trace([[1, 2], [3, 4]]) == 5
    try:
        trace([[1, 2, 3]])
        assert False
    except ValueError:
        pass
