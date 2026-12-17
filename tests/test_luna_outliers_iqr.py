"""اختبارات luna_outliers_iqr — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_outliers_iqr import (
        iqr,
        is_outlier,
        outliers_iqr,
        outlier_ratio,
        quartiles_of,
        tukey_bounds,
        winsorize,
)


DATA = [1, 2, 3, 4, 5, 6, 7, 8, 9, 100]


def test_quartiles():
        q1, q2, q3 = quartiles_of([1, 2, 3, 4, 5, 6, 7, 8])
        assert q1 == 2.5
        assert q2 == 4.5
        assert q3 == 6.5


def test_quartiles_bad():
        try:
                quartiles_of([1, 2])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_iqr():
        assert iqr([1, 2, 3, 4, 5, 6, 7, 8]) == 4.0


def test_tukey_bounds():
        low, high = tukey_bounds([1, 2, 3, 4, 5, 6, 7, 8])
        assert low == -3.5
        assert high == 12.5


def test_outliers():
        assert outliers_iqr(DATA) == [100]
        assert outliers_iqr([1, 2, 3, 4]) == []


def test_is_outlier():
        assert is_outlier(100, DATA) is True
        assert is_outlier(5, DATA) is False


def test_outlier_ratio():
        assert outlier_ratio(DATA) == 0.1


def test_winsorize():
        out = winsorize(DATA)
        assert max(out) == 17.5
        assert min(out) == -8.5
