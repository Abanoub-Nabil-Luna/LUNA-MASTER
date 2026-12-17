"""اختبارات luna_weekly_review — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_weekly_review import (
    best_and_worst,
    consistent_days,
    review_notes,
    week_over_week,
    weekly_score,
)


def test_score():
    assert weekly_score([100, 50]) == 75.0
    assert weekly_score([]) == 0.0
    try:
        weekly_score([150])
        assert False
    except ValueError:
        pass


def test_best_worst():
    best, worst = best_and_worst([30, 90, 60])
    assert (best, worst) == (1, 0)
    assert best_and_worst([]) == (None, None)


def test_consistent():
    assert consistent_days([80, 90, 40], 70) == 2
    try:
        consistent_days([1], 150)
        assert False
    except ValueError:
        pass


def test_week_over_week():
    assert week_over_week([80, 60], [50, 50]) == 20.0
    assert week_over_week([], [50]) == 0.0


def test_notes():
    notes = review_notes([90, 85])
    assert notes[0] == "excellent"
    assert review_notes([]) == ["no data"]
    notes = review_notes([30])
    assert notes[0] == "needs improvement"
