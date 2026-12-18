"""اختبارات luna_daily_standup — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_daily_standup import (
    attendance_pct,
    blockers_report,
    overtime,
    standup_minutes,
    standup_quality,
)


def test_standup_minutes():
    assert standup_minutes(5) == 10
    assert standup_minutes(1) == 2
    try:
        standup_minutes(0)
        assert False
    except ValueError:
        pass


def test_overtime():
    assert overtime(20) == 5
    assert overtime(10) == 0
    assert overtime(15) == 0
    try:
        overtime(20, 0)
        assert False
    except ValueError:
        pass


def test_blockers_report():
    raises = {"ali": True, "sara": False, "omar": True}
    report = blockers_report(raises)
    assert report["blocked"] == ["ali", "omar"]
    assert report["count"] == 2
    try:
        blockers_report("x")
        assert False
    except ValueError:
        pass


def test_attendance_pct():
    assert attendance_pct(4, 5) == 80.0
    assert attendance_pct(5, 5) == 100.0
    try:
        attendance_pct(6, 5)
        assert False
    except ValueError:
        pass


def test_standup_quality():
    assert standup_quality(10, 0, 100) == 100.0
    assert standup_quality(20, 1, 80) == 72.0
    assert standup_quality(60, 5, 0) == 0.0
