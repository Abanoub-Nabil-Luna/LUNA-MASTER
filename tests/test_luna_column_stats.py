"""اختبارات luna_column_stats — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_column_stats import (
    column_range,
    column_summary,
    null_ratio,
    numeric_column,
    type_counts,
)


def test_numeric_column():
    assert numeric_column([1, "a", 2.5, True, None]) == [1.0, 2.5]
    assert numeric_column([]) == []


def test_summary():
    summary = column_summary([1, 2, 3])
    assert summary == {"count": 3, "mean": 2.0, "min": 1.0, "max": 3.0}
    try:
        column_summary(["a"])
        assert False
    except ValueError:
        pass


def test_range():
    assert column_range([1, 10, 4]) == 9.0
    try:
        column_range([])
        assert False
    except ValueError:
        pass


def test_null_ratio():
    assert null_ratio([1, None, "", 2]) == 50.0
    assert null_ratio([]) == 0.0


def test_type_counts():
    counts = type_counts([1, "a", None, True])
    assert counts == {"number": 1, "text": 1, "other": 2}
