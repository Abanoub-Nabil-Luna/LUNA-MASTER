"""Tests for the communication planner."""

import pytest

from modules.generated.communication.planner_communication import adjust_plan, build_plan, plan_summary


def test_build_plan_spreads_items_and_reserves_review():
    steps = build_plan("هدف", ["1", "2", "3", "4", "5"], 4)
    assert steps[-1].items[0].startswith("مراجعة")
    assert sum(s.load for s in steps[:-1]) == 5
    assert len(steps) == 3


def test_build_plan_rejects_degenerate_input():
    with pytest.raises(ValueError):
        build_plan("هدف", ["1"], 1)
    with pytest.raises(ValueError):
        build_plan("هدف", [], 5)


def test_adjust_plan_moves_skipped_items():
    steps = build_plan("هدف", ["1", "2", "3", "4"], 4)
    adjusted = adjust_plan(steps, skip_day=1)
    assert all(s.day != 1 for s in adjusted)
    carried = [i for s in adjusted for i in s.items if not i.startswith("مراجعة")]
    assert sorted(carried) == ["1", "2", "3", "4"]


def test_plan_summary_counts():
    steps = build_plan("قراءة", ["أ", "ب", "ج"], 3)
    text = plan_summary("قراءة", steps)
    assert "2 أيام" in text and "3 بند" in text
