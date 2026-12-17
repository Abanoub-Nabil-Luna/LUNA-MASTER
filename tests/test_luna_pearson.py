"""اختبارات luna_pearson — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pearson import (
        correlation_strength,
        covariance_of,
        pearson,
        spearman,
)


def test_pearson_perfect():
        assert abs(pearson([1, 2, 3], [2, 4, 6]) - 1.0) < 1e-12
        assert abs(pearson([1, 2, 3], [3, 2, 1]) + 1.0) < 1e-12


def test_pearson_zero():
        assert abs(pearson([1, 2, 3, 4], [2, 1, 2, 1])) < 1e-12


def test_pearson_bad():
        try:
                pearson([1], [1, 2])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_pearson_zero_variance():
        try:
                pearson([1, 1, 1], [1, 2, 3])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_spearman_monotonic():
        assert abs(spearman([1, 2, 3], [10, 20, 30]) - 1.0) < 1e-12
        assert abs(spearman([1, 2, 3], [10, 20, 5]) - 0.5) < 1e-12


def test_covariance():
        assert abs(covariance_of([1, 2, 3], [4, 5, 6]) - 1.0) < 1e-12


def test_correlation_strength():
        assert correlation_strength(0.9) == "قوي"
        assert correlation_strength(0.6) == "متوسط"
        assert correlation_strength(0.3) == "ضعيف"
        assert correlation_strength(0.05) == "مهمل"
