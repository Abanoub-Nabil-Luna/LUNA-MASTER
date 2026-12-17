"""اختبارات luna_matrix_multiply — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_matrix_multiply import (
        add,
        identity,
        multiply,
        power,
        scale,
        trace,
        transpose,
        validate,
)


def test_multiply():
        a = [[1, 2], [3, 4]]
        b = [[5, 6], [7, 8]]
        assert multiply(a, b) == [[19, 22], [43, 50]]


def test_multiply_dimension_bad():
        try:
                multiply([[1, 2]], [[1, 2]])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_identity():
        assert identity(2) == [[1, 0], [0, 1]]


def test_power():
        m = [[1, 1], [0, 1]]
        assert power(m, 3) == [[1, 3], [0, 1]]
        assert power(m, 0) == identity(2)


def test_trace():
        assert trace([[1, 2], [3, 4]]) == 5


def test_trace_non_square():
        try:
                trace([[1, 2, 3]])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_transpose():
        assert transpose([[1, 2, 3]]) == [[1], [2], [3]]


def test_scale():
        assert scale([[1, 2]], 3) == [[3, 6]]


def test_add():
        assert add([[1, 2]], [[3, 4]]) == [[4, 6]]


def test_validate():
        assert validate([[1], [2]]) == (2, 1)
