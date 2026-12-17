"""اختبارات luna_three_sum — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_three_sum import (
    has_three_sum,
    three_sum,
    three_sum_closest,
    three_sum_smaller,
)


def test_three_sum():
    result = three_sum([-1, 0, 1, 2, -1, -4], 0)
    assert result == [[-1, -1, 2], [-1, 0, 1]]
    assert three_sum([], 0) == []
    assert three_sum([0], 0) == []


def test_closest():
    assert three_sum_closest([-1, 2, 1, -4], 1) == 2
    assert three_sum_closest([0, 0, 0], 1) == 0


def test_closest_bad():
    try:
        three_sum_closest([1, 2], 5)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_smaller():
    assert three_sum_smaller([-2, 0, 1, 3], 2) == 2
    assert three_sum_smaller([], 5) == 0


def test_has():
    assert has_three_sum([1, 2, 3], 6) is True
    assert has_three_sum([1, 2], 6) is False
