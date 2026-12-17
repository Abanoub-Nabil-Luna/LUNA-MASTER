"""اختبارات luna_pomodoro_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pomodoro_timer import (
    CYCLES_BEFORE_LONG,
    pomodoro_plan,
    pomodoros_completed,
    total_minutes,
    work_share,
)


def test_plan():
    plan = pomodoro_plan(cycles=2)
    assert plan == [
        ("work", 25), ("short_break", 5),
        ("work", 25), ("short_break", 5),
    ]


def test_long_break():
    plan = pomodoro_plan(cycles=4)
    kinds = [kind for kind, _ in plan]
    assert kinds.count("long_break") == 1
    assert kinds[-1] == "long_break"


def test_totals():
    plan = pomodoro_plan(cycles=2)
    assert total_minutes(plan) == 60
    try:
        work_share([])
        assert False
    except ValueError:
        pass


def test_work_share():
    plan = pomodoro_plan(cycles=2)
    assert work_share(plan) == 83.33


def test_completed():
    assert pomodoros_completed(50) == 2
    assert pomodoros_completed(24) == 0
    try:
        pomodoros_completed(10, 0)
        assert False
    except ValueError:
        pass
