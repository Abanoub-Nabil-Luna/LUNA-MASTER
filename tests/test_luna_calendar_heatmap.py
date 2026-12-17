"""اختبارات luna_calendar_heatmap — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calendar_heatmap import (
    active_days,
    heat_levels,
    month_grid,
    streak_heatmap,
)


def test_levels():
    assert heat_levels([1, 2, 3, 4]) == [1, 1, 2, 3]
    assert heat_levels([5, 5]) == [1, 1]
    assert heat_levels([]) == []
    try:
        heat_levels([1], levels=0)
        assert False
    except ValueError:
        pass


def test_active():
    assert active_days([1, 5, 0, 7], 5) == 2
    try:
        active_days([1], -1)
        assert False
    except ValueError:
        pass


def test_heatmap():
    assert streak_heatmap([0, 1, 5]) == ".o#"
    assert streak_heatmap([]) == ""


def test_month_grid():
    weeks = month_grid(list(range(1, 31)), 30)
    assert len(weeks) == 5
    assert len(weeks[0]) == 7
    assert len(weeks[-1]) == 2
    try:
        month_grid([1], 30)
        assert False
    except ValueError:
        pass
