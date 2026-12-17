"""اختبارات luna_matrix_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_matrix_ops import (
    add,
    col_vector,
    determinant,
    equals,
    flatten,
    from_flat,
    identity,
    multiply,
    row_vector,
    scale,
    trace,
    transpose,
    validate,
    zeros,
)


def test_validate():
    assert validate([[1, 2], [3, 4]]) == (2, 2)


def test_validate_ragged():
    try:
        validate([[1, 2], [3]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_validate_non_numeric():
    try:
        validate([[1, "x"]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_zeros_identity():
    assert zeros(2, 3) == [[0, 0, 0], [0, 0, 0]]
    assert identity(3) == [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def test_zeros_bad():
    try:
        zeros(0, 2)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_transpose():
    assert transpose([[1, 2, 3], [4, 5, 6]]) == [[1, 4], [2, 5], [3, 6]]


def test_add():
    assert add([[1]], [[2]]) == [[3]]
    out = add([[1, 2], [3, 4]], [[10, 20], [30, 40]])
    assert out == [[11, 22], [33, 44]]


def test_add_mismatch():
    try:
        add([[1, 2]], [[1], [2]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_scale():
    assert scale([[1, -2]], 2) == [[2, -4]]


def test_multiply():
    out = multiply([[1, 2], [3, 4]], [[5, 6], [7, 8]])
    assert out == [[19, 22], [43, 50]]
    out2 = multiply([[2, 0], [0, 2]], identity(2))
    assert out2 == [[2, 0], [0, 2]]


def test_multiply_inner_mismatch():
    try:
        multiply([[1, 2]], [[1], [2], [3]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_determinant_2x2():
    assert determinant([[3, 8], [4, 6]]) == -14


def test_determinant_3x3():
    out = determinant([[6, 1, 1], [4, -2, 5], [2, 8, 7]])
    assert out == -306


def test_determinant_unsupported():
    try:
        determinant([[1, 2, 3, 4], [1, 2, 3, 4], [1, 2, 3, 4], [1, 2, 3, 4]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_trace():
    assert trace([[1, 2], [3, 4]]) == 5


def test_row_col_vectors():
    m = [[1, 2], [3, 4]]
    assert row_vector(m, 0) == [1, 2]
    assert col_vector(m, 1) == [2, 4]


def test_row_col_bad_index():
    try:
        row_vector([[1]], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_equals_tolerance():
    assert equals([[1.0]], [[1.0000001]], tolerance=1e-3) is True
    assert equals([[1.0]], [[2.0]], tolerance=0.5) is False
    assert equals([[1]], [[1, 2]]) is False


def test_flatten_from_flat():
    flat = flatten([[1, 2], [3, 4]])
    assert flat == [1, 2, 3, 4]
    assert from_flat(flat, 2) == [[1, 2], [3, 4]]


def test_from_flat_bad():
    try:
        from_flat([1, 2, 3], 2)
        assert False, "expected ValueError"
    except ValueError:
        pass
