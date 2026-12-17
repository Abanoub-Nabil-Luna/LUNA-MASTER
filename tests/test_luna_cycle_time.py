"""اختبارات luna_cycle_time — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cycle_time import (
    average_cycle,
    cycle_time,
    lead_vs_cycle,
    percentile_85,
    throughput_window,
)


def test_cycle():
    assert cycle_time([(0, 5), (2, 4)]) == [5, 2]
    try:
        cycle_time([(5, 0)])
        assert False
    except ValueError:
        pass


def test_average():
    assert average_cycle([4, 6]) == 5.0
    assert average_cycle([]) == 0.0


def test_lead_vs_cycle():
    assert lead_vs_cycle([10, 8], [6, 5]) == 3.5
    try:
        lead_vs_cycle([1], [2])
        assert False
    except ValueError:
        pass


def test_percentile():
    times = list(range(1, 11))
    assert percentile_85(times) == 9
    assert percentile_85([]) == 0


def test_throughput():
    assert throughput_window([0, 1, 5, 9], 7) == 3
    try:
        throughput_window([1], 0)
        assert False
    except ValueError:
        pass
