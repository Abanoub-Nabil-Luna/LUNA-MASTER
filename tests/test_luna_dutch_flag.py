"""اختبارات luna_dutch_flag — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dutch_flag import (
        dutch_flag_partition,
        partition_around,
        sort_three_colors,
        three_way_split,
        zone_report,
)


def test_dutch_partition():
        values, zones = dutch_flag_partition([2, 1, 3, 1, 2, 3], 2)
        assert values == [1, 1, 2, 2, 3, 3]
        assert zones["low"] == 2
        assert zones["high"] == 6


def test_sort_three_colors():
        assert sort_three_colors([2, 0, 2, 1, 1, 0]) == [0, 0, 1, 1, 2, 2]
        assert sort_three_colors([1]) == [1]
        assert sort_three_colors([]) == []


def test_sort_three_colors_bad():
        try:
                sort_three_colors([0, 5])
                assert False, "expected ValueError"
        except ValueError:
                pass


def test_three_way_split():
        less, between, greater = three_way_split([1, 5, 10, 7, 3], 4, 8)
        assert less == [1, 3]
        assert between == [5, 7]
        assert greater == [10]


def test_partition_around():
        less, ge = partition_around([5, 1, 9, 3], 5)
        assert less == [1, 3]
        assert ge == [5, 9]


def test_zone_report():
        report = zone_report([1, 2, 2, 3], 2)
        assert report == {"smaller": 1, "equal": 2, "greater": 1}
