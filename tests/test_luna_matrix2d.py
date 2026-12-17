"""اختبارات luna_matrix2d — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_matrix2d import (
    add,
    col,
    determinant,
    flatten,
    from_rows,
    identity,
    matmul,
    row,
    scale,
    shape,
    sub,
    to_text,
    trace,
    transpose,
    zeros,
)


def test_shape_and_zeros():
    m = zeros(2, 3)
    assert shape(m) == (2, 3)
    assert m[1][2] == 0.0


def test_zeros_invalid():
    try:
        zeros(0, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_identity():
    assert identity(3)[1][1] == 1.0
    assert identity(2)[0][1] == 0.0


def test_add_sub():
    a = [[1, 2], [3, 4]]
    b = [[5, 6], [7, 8]]
    assert add(a, b) == [[6, 8], [10, 12]]
    assert sub(b, a) == [[4, 4], [4, 4]]


def test_add_shape_mismatch():
    try:
        add([[1]], [[1, 2]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_scale():
    assert scale([[1, -2]], 3) == [[3, -6]]


def test_matmul_basic():
    a = [[1, 2], [3, 4]]
    b = [[5, 6], [7, 8]]
    assert matmul(a, b) == [[19, 22], [43, 50]]


def test_matmul_identity():
    a = [[1, 2], [3, 4]]
    assert matmul(a, identity(2)) == a


def test_matmul_inner_mismatch():
    try:
        matmul([[1, 2]], [[1, 2]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_transpose():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_determinant_1_2_3():
    assert determinant([[7]]) == 7
    assert determinant([[1, 2], [3, 4]]) == -2
    assert determinant([[1, 2, 3], [4, 5, 6], [7, 8, 10]]) == -3.0


def test_determinant_4x4():
    m = [
        [2, 0, 0, 0],
        [0, 3, 0, 0],
        [0, 0, 4, 0],
        [0, 0, 0, 5],
    ]
    assert determinant(m) == 120.0


def test_determinant_non_square_raises():
    try:
        determinant([[1, 2, 3], [4, 5, 6]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_trace():
    assert trace([[1, 2], [3, 4]]) == 5


def test_row_col_flatten():
    m = [[1, 2], [3, 4]]
    assert row(m, 1) == [3, 4]
    assert col(m, 1) == [2, 4]
    assert flatten(m) == [1, 2, 3, 4]


def test_from_rows_fill():
    m = from_rows([[1, 2, 3], [4]])
    assert m == [[1, 2, 3], [4, 0.0, 0.0]]


def test_to_text():
    text = to_text([[1, 2], [3, 4]], precision=1)
    lines = text.splitlines()
    assert lines[0] == "1.0 2.0"
    assert lines[1] == "3.0 4.0"
