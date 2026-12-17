"""اختبارات luna_workout_plan — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_workout_plan import (
    one_rep_max_estimate,
    progressive_overload,
    rest_day_balance,
    volume_estimate,
    weekly_plan,
)


def test_plan():
    assert weekly_plan(["push", "pull"], 4) == ["push", "pull", "push", "pull"]
    assert weekly_plan([], 3) == []
    try:
        weekly_plan(["x"], 0)
        assert False
    except ValueError:
        pass


def test_volume():
    assert volume_estimate(3, 10, 50) == 1500.0
    try:
        volume_estimate(0, 10, 50)
        assert False
    except ValueError:
        pass


def test_orm():
    assert one_rep_max_estimate(100, 5) == 116.7
    try:
        one_rep_max_estimate(0, 5)
        assert False
    except ValueError:
        pass


def test_overload():
    plan = progressive_overload(50, 3, 2.5)
    assert plan == [50.0, 52.5, 55.0]
    try:
        progressive_overload(50, 0)
        assert False
    except ValueError:
        pass


def test_rest_balance():
    assert rest_day_balance(7, 2) == 28.6
    try:
        rest_day_balance(7, 8)
        assert False
    except ValueError:
        pass

