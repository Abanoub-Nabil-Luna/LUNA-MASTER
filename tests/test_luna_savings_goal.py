"""اختبارات luna_savings_goal — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_savings_goal import (
    goal_status,
    interest_growth,
    monthly_need,
    months_needed,
    progress_pct,
)


def test_monthly_need():
    assert monthly_need(1200, 12) == 100.0
    assert monthly_need(1000, 10, 500) == 50.0
    assert monthly_need(100, 5, 200) == 0.0
    try:
        monthly_need(100, 0)
        assert False
    except ValueError:
        pass


def test_months_needed():
    assert months_needed(1200, 100) == 12
    assert months_needed(1050, 100) == 11
    assert months_needed(500, 100, 600) == 0
    try:
        months_needed(1000, 0)
        assert False
    except ValueError:
        pass


def test_progress_pct():
    assert progress_pct(1000, 250) == 25.0
    assert progress_pct(1000, 1500) == 100.0
    try:
        progress_pct(0, 100)
        assert False
    except ValueError:
        pass


def test_interest_growth():
    assert interest_growth(1000, 0.1, 2) == 1200.0
    assert interest_growth(1000, 0, 5) == 1000.0
    try:
        interest_growth(-1, 0.1, 2)
        assert False
    except ValueError:
        pass


def test_goal_status():
    status = goal_status(1000, 500, 5, 100)
    assert status == {"pct": 50.0, "monthly_need": 100.0, "on_track": True}
    status = goal_status(1000, 500, 5, 50)
    assert status["on_track"] is False
