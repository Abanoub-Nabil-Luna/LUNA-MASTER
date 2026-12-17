"""اختبارات luna_find_median — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_find_median import (
    median,
    median_ignoring_none,
    median_of_medians,
    quartile_median_split,
)


def test_median():
    assert median([3, 1, 2]) == 2.0
    assert median([1, 2, 3, 4]) == 2.5
    assert median([7]) == 7.0


def test_median_bad():
    try:
        median([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_medians_agreement():
    values = [12, 3, 7, 1, 9, 20, 4, 8, 15, 6, 11]
    assert median_of_medians(list(values)) == sorted(values)[len(values) // 2]


def test_ignoring_none():
    assert median_ignoring_none([1, None, 3]) == 2.0
    assert median_ignoring_none([None, None]) is None
    try:
        median_ignoring_none([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_quartiles():
    info = quartile_median_split([1, 2, 3, 4, 5, 6, 7])
    assert info["median"] == 4.0
    assert info["q1"] == 2.0
    assert info["q3"] == 6.0
