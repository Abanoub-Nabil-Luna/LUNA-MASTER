"""اختبارات luna_focus_session — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_focus_session import (
    FocusTracker,
    streak_days,
    weekly_summary,
)


def test_tracker():
    tracker = FocusTracker(daily_target_minutes=60)
    tracker.log_session(25)
    tracker.log_session(35)
    assert tracker.total_today() == 60
    assert tracker.target_progress() == 100.0
    assert tracker.target_met() is True
    assert tracker.longest_session() == 35


def test_tracker_not_met():
    tracker = FocusTracker(daily_target_minutes=120)
    tracker.log_session(30)
    assert tracker.target_met() is False
    assert tracker.target_progress() == 25.0


def test_tracker_errors():
    try:
        FocusTracker(daily_target_minutes=0)
        assert False
    except ValueError:
        pass
    tracker = FocusTracker()
    try:
        tracker.log_session(-5)
        assert False
    except ValueError:
        pass


def test_streak():
    assert streak_days([30, 60, 0, 45, 50], 30) == 2
    assert streak_days([], 30) == 0
    try:
        streak_days([1], -1)
        assert False
    except ValueError:
        pass


def test_weekly():
    summary = weekly_summary([30, 60, 90])
    assert summary == {"total": 180, "average": 60.0, "days": 3}
    assert weekly_summary([]) == {"total": 0, "average": 0.0, "days": 0}

