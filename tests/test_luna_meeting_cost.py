"""اختبارات luna_meeting_cost — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meeting_cost import (
    annualized_cost,
    meeting_cost,
    series_cost,
    shorter_meeting_savings,
    time_budget_percent,
)


def test_single():
    assert meeting_cost(4, 60, 50) == 200.0
    assert meeting_cost(2, 30, 60) == 60.0


def test_single_errors():
    try:
        meeting_cost(0, 60, 50)
        assert False
    except ValueError:
        pass
    try:
        meeting_cost(4, -10, 50)
        assert False
    except ValueError:
        pass


def test_series():
    total = series_cost([(4, 60), (2, 30)], 60)
    assert total == 260.0
    assert series_cost([], 60) == 0.0


def test_annual():
    assert annualized_cost(100, weeks=52) == 5200.0
    try:
        annualized_cost(100, weeks=0)
        assert False
    except ValueError:
        pass


def test_budget():
    assert time_budget_percent(240, 2400) == 10.0
    try:
        time_budget_percent(10, 0)
        assert False
    except ValueError:
        pass


def test_savings():
    assert shorter_meeting_savings(4, 15, 60, 2) == 120.0

