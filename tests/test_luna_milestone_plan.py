"""اختبارات luna_milestone_plan — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_milestone_plan import (
    build_milestones,
    milestone_status,
    next_milestone,
    pct_to_next,
    plan_summary,
)


def test_build_milestones():
    assert build_milestones(100, 4) == [25.0, 50.0, 75.0, 100.0]
    assert build_milestones(10, 3) == [3.33, 6.67, 10.0]
    try:
        build_milestones(100, 0)
        assert False
    except ValueError:
        pass


def test_next_milestone():
    milestones = [25.0, 50.0, 75.0, 100.0]
    assert next_milestone(30, milestones) == 50.0
    assert next_milestone(100, milestones) is None


def test_pct_to_next():
    milestones = [50.0, 100.0]
    assert pct_to_next(25, milestones) == 50.0
    assert pct_to_next(120, milestones) == 100.0


def test_milestone_status():
    assert milestone_status(60, 50) == "done"
    assert milestone_status(30, 50) == "halfway"
    assert milestone_status(10, 50) == "early"
    try:
        milestone_status(10, 0)
        assert False
    except ValueError:
        pass


def test_plan_summary():
    milestones = [25.0, 50.0, 75.0, 100.0]
    summary = plan_summary(60, milestones)
    assert summary["done"] == 2
    assert summary["total"] == 4
    assert summary["pct"] == 50.0
    try:
        plan_summary(0, [])
        assert False
    except ValueError:
        pass
