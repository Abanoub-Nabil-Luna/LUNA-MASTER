"""اختبارات luna_weekly_review — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_weekly_review import (
    average_metric,
    best_metric,
    overall_score,
    week_report,
    worst_metric,
)


def test_average_metric():
    assert average_metric([1, 2, 3]) == 2.0
    try:
        average_metric([])
        assert False
    except ValueError:
        pass


def test_week_report():
    metrics = {
        "sleep": [7, 8],
        "steps": [8000, 9000],
        "water": [2000, 2200],
        "focus": [3, 4],
    }
    report = week_report(metrics)
    assert report["sleep"] == 7.5
    assert report["focus"] == 3.5
    try:
        week_report({"sleep": [7]})
        assert False
    except KeyError:
        pass


def test_overall_score():
    report = {"sleep": 8, "steps": 8000}
    targets = {"sleep": 8, "steps": 10000}
    assert overall_score(report, targets) == 90.0
    try:
        overall_score(report, {"sleep": -1})
        assert False
    except ValueError:
        pass


def test_best_metric():
    report = {"sleep": 7, "steps": 8000}
    assert best_metric(report) == "steps"


def test_worst_metric():
    report = {"sleep": 7, "steps": 8000}
    assert worst_metric(report) == "sleep"
