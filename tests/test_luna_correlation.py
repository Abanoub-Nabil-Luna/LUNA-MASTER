"""اختبارات luna_correlation — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_correlation import (
    correlation_matrix,
    interpret,
    kendall_tau,
    pearson,
    spearman,
    strongest_pair,
)


def test_pearson_perfect_positive():
    assert abs(pearson([1, 2, 3, 4], [10, 20, 30, 40]) - 1.0) < 1e-9


def test_pearson_perfect_negative():
    assert abs(pearson([1, 2, 3], [30, 20, 10]) + 1.0) < 1e-9


def test_pearson_zero():
    assert abs(pearson([-2, -1, 0, 1, 2], [4, 1, 0, 1, 4])) < 1e-9


def test_pearson_zero_variance():
    assert pearson([5, 5, 5], [1, 2, 3]) == 0.0


def test_pearson_clamped():
    r = pearson([1, 2, 3], [1.5, 2.5, 3.5])
    assert -1.0 <= r <= 1.0


def test_spearman_monotonic_perfect():
    assert abs(spearman([1, 2, 3, 100], [5, 7, 11, 12]) - 1.0) < 1e-9


def test_spearman_handles_outlier():
    r1 = spearman([1, 2, 3, 1000], [2, 4, 6, 8])
    assert abs(r1 - 1.0) < 1e-9


def test_kendall_signs():
    assert kendall_tau([1, 2, 3, 4], [10, 20, 30, 40]) > 0.9
    assert kendall_tau([1, 2, 3, 4], [40, 30, 20, 10]) < -0.9


def test_kendall_length_check():
    try:
        kendall_tau([1], [1, 2])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_interpret():
    assert interpret(0.95) == "very strong"
    assert interpret(0.8) == "strong"
    assert interpret(0.6) == "moderate"
    assert interpret(0.4) == "weak"
    assert interpret(0.1) == "negligible"
    assert interpret(-0.85) == "strong"


def test_correlation_matrix_shape_and_diagonal():
    cols = [[1, 2, 3], [2, 4, 6], [3, 2, 1]]
    m = correlation_matrix(cols)
    assert len(m) == 3 and len(m[0]) == 3
    for i in range(3):
        assert m[i][i] == 1.0
    assert abs(m[0][1] - 1.0) < 1e-9


def test_correlation_matrix_length_mismatch():
    try:
        correlation_matrix([[1, 2], [1, 2, 3]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_strongest_pair():
    cols = [[1, 2, 3], [2, 4, 6], [3, 2, 1]]
    names = ["a", "b", "c"]
    result = strongest_pair(cols, names)
    assert result["a"] == "a"
    assert result["b"] == "b"
    assert result["abs"] > 0.9
