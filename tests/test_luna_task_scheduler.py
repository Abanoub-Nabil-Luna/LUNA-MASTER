"""اختبارات luna_task_scheduler — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_task_scheduler import (
    completion_times,
    is_schedule_valid,
    least_interval,
    round_robin_schedule,
)


def test_least_interval():
    assert least_interval(["a", "a", "a", "b", "b", "b"], 2) == 8
    assert least_interval(["a", "b", "c"], 0) == 3
    assert least_interval([], 5) == 0
    assert least_interval(["a", "a"], 0) == 2


def test_least_interval_errors():
    try:
        least_interval(["a"], -1)
        assert False
    except ValueError:
        pass


def test_round_robin():
    order = round_robin_schedule([["a", "a"], ["b", "b"]], 1)
    assert order == [["a", "a"], ["b", "b"], ["a"], ["b"]]
    assert round_robin_schedule([], 1) == []


def test_completion_times():
    assert completion_times([4, 3, 2, 1], 2) == 5
    assert completion_times([], 3) == 0
    try:
        completion_times([1], 0)
        assert False
    except ValueError:
        pass


def test_schedule_valid():
    assert is_schedule_valid(["a", "b", "c"], [("a", "b")]) is True
    assert is_schedule_valid(["b", "a", "c"], [("a", "b")]) is False
    assert is_schedule_valid(["a", "a"], []) is False
