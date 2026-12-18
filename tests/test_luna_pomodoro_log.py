"""اختبارات luna_pomodoro_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pomodoro_log import (
    daily_goal_check,
    focus_ratio,
    session_breaks,
    total_minutes,
    week_summary,
)


def test_session_breaks():
    assert session_breaks(4) == {"short": 3, "long": 1}
    assert session_breaks(8) == {"short": 6, "long": 2}
    assert session_breaks(0) == {"short": 0, "long": 0}


def test_total_minutes():
    assert total_minutes(4) == 140
    assert total_minutes(0) == 0
    try:
        total_minutes(-1)
        assert False
    except ValueError:
        pass


def test_focus_ratio():
    assert focus_ratio(4) == 71.4
    try:
        focus_ratio(0)
        assert False
    except ValueError:
        pass


def test_daily_goal_check():
    assert daily_goal_check(8) is True
    assert daily_goal_check(7) is False
    try:
        daily_goal_check(5, 0)
        assert False
    except ValueError:
        pass


def test_week_summary():
    summary = week_summary([8, 8, 8, 8, 8])
    assert summary["total"] == 40
    assert summary["average"] == 8.0
    assert summary["minutes"] == 1000
    try:
        week_summary([])
        assert False
    except ValueError:
        pass
