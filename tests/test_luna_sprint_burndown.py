"""اختبارات luna_sprint_burndown — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sprint_burndown import (
    actual_pace,
    ahead_or_behind,
    completion_pct,
    days_needed,
    ideal_line,
)


def test_ideal_line():
    line = ideal_line(10, 5)
    assert line == [10.0, 8.0, 6.0, 4.0, 2.0, 0.0]
    try:
        ideal_line(10, 0)
        assert False
    except ValueError:
        pass


def test_actual_pace():
    assert actual_pace([10, 6, 2]) == 4.0
    assert actual_pace([10, 10]) == 0.0
    try:
        actual_pace([10])
        assert False
    except ValueError:
        pass


def test_ahead_or_behind():
    assert ahead_or_behind([10, 5], [10, 6]) == "ahead"
    assert ahead_or_behind([10, 8], [10, 6]) == "behind"
    assert ahead_or_behind([10, 6], [10, 6]) == "on_track"
    try:
        ahead_or_behind([10], [10])
        assert False
    except ValueError:
        pass


def test_days_needed():
    assert days_needed(9, 4.0) == 3
    assert days_needed(0, 4.0) == 0
    try:
        days_needed(5, 0)
        assert False
    except ValueError:
        pass


def test_completion_pct():
    assert completion_pct([10, 5]) == 50.0
    assert completion_pct([10, 0]) == 100.0
    try:
        completion_pct([0, 0])
        assert False
    except ValueError:
        pass
