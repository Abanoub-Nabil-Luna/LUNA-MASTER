"""اختبارات luna_range_sum_query — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_range_sum_query import (
    RangeSum2D,
    RangeSumQuery,
    max_subarray_kadane,
    prefix_maxima,
)


def test_range_sum():
    query = RangeSumQuery([1, 2, 3, 4, 5])
    assert query.sum_range(0, 4) == 15
    assert query.sum_range(1, 3) == 9
    assert query.sum_range(2, 2) == 3


def test_range_sum_errors():
    query = RangeSumQuery([1, 2])
    try:
        query.sum_range(0, 5)
        assert False
    except IndexError:
        pass
    try:
        query.sum_range(2, 1)
        assert False
    except IndexError:
        pass


def test_2d():
    matrix = [[1, 2], [3, 4]]
    query = RangeSum2D(matrix)
    assert query.sum_region(0, 0, 1, 1) == 10
    assert query.sum_region(0, 0, 0, 0) == 1
    assert query.sum_region(1, 1, 1, 1) == 4


def test_kadane():
    assert max_subarray_kadane([-2, 1, -3, 4, -1, 2, 1, -5, 4]) == 6
    assert max_subarray_kadane([-5]) == -5
    assert max_subarray_kadane([1, 2, 3]) == 6


def test_prefix_maxima():
    assert prefix_maxima([3, 1, 4, 1, 5]) == [3, 3, 4, 4, 5]
    assert prefix_maxima([]) == []
