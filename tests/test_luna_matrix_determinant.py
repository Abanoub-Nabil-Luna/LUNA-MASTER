"""اختبارات luna_matrix_determinant — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_matrix_determinant import (
        determinant_2x2,
        determinant_3x3,
        inverse_2x2,
        is_singular_2x2,
        minor,
        solve_2x2,
)


def test_det_2x2():
        assert determinant_2x2([[1, 2], [3, 4]]) == -2
        assert determinant_2x2([[3, 8], [4, 6]]) == -14


def test_det_2x2_bad_shape():
        try:
                determinant_2x2([[1, 2, 3], [1, 2, 3]])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_det_3x3():
        m = [[6, 1, 1], [4, -2, 5], [2, 8, 7]]
        assert determinant_3x3(m) == -306


def test_minor():
        m = [[1, 2], [3, 4]]
        assert minor(m, 0, 0) == [[4]]
        assert minor(m, 1, 1) == [[1]]


def test_inverse_2x2():
        inv = inverse_2x2([[4, 7], [2, 6]])
        assert inv[0][0] == 0.6
        assert inv[1][1] == 0.4


def test_inverse_singular():
        try:
                inverse_2x2([[1, 2], [2, 4]])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_is_singular():
        assert is_singular_2x2([[1, 2], [2, 4]]) is True
        assert is_singular_2x2([[1, 2], [3, 4]]) is False


def test_solve_2x2():
        x = solve_2x2([[2, 1], [1, 3]], [5, 10])
        assert abs(x[0] - 1.0) < 1e-9
        assert abs(x[1] - 3.0) < 1e-9


def test_solve_no_solution():
        try:
                solve_2x2([[1, 2], [2, 4]], [1, 2])
                assert False, "expected ValueError"
        except ValueError:
                pass
