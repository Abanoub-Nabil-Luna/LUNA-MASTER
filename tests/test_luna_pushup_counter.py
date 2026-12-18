"""اختبارات luna_pushup_counter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pushup_counter import (
    improvement_pct,
    ladder_plan,
    level,
    weekly_volume,
)


def test_level():
    assert level(5) == "beginner"
    assert level(15) == "intermediate"
    assert level(30) == "advanced"
    assert level(50) == "elite"
    assert level(0) == "beginner"
    try:
        level(-3)
        assert False
    except ValueError:
        pass


def test_ladder_plan():
    plan = ladder_plan(50)
    assert len(plan) == 5
    assert plan[0] == 40
    assert plan[0] > plan[-1] >= 1
    assert all(rep >= 1 for rep in plan)
    try:
        ladder_plan(0)
        assert False
    except ValueError:
        pass


def test_weekly_volume():
    assert weekly_volume([10, 8, 6], 3) == 72
    assert weekly_volume([10, 10], 1) == 20
    try:
        weekly_volume([10], 0)
        assert False
    except ValueError:
        pass


def test_improvement_pct():
    assert improvement_pct(20, 30) == 50.0
    assert improvement_pct(20, 10) == -50.0
    assert improvement_pct(20, 20) == 0.0
    try:
        improvement_pct(0, 10)
        assert False
    except ValueError:
        pass
