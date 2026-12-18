"""اختبارات luna_posture_score — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_posture_score import (
    aligned_count,
    break_advice,
    daily_posture_log,
    posture_score,
    sitting_hours_risk,
)


def test_aligned_count():
    flags = {"ears": True, "shoulders": True, "hips": False}
    assert aligned_count(flags) == 2
    assert aligned_count({}) == 0
    try:
        aligned_count("x")
        assert False
    except ValueError:
        pass


def test_posture_score():
    assert posture_score({"ears": True, "shoulders": True, "hips": True}) == 100.0
    assert posture_score({}) == 0.0


def test_break_advice():
    assert break_advice(100) == "keep_going"
    assert break_advice(80) == "minor_fix"
    assert break_advice(30) == "stretch_now"
    try:
        break_advice(150)
        assert False
    except ValueError:
        pass


def test_sitting_hours_risk():
    assert sitting_hours_risk(3) == "low"
    assert sitting_hours_risk(6) == "moderate"
    assert sitting_hours_risk(10) == "high"
    try:
        sitting_hours_risk(-1)
        assert False
    except ValueError:
        pass


def test_daily_posture_log():
    log = daily_posture_log([
        {"ears": True, "shoulders": True, "hips": True},
        {"ears": True, "shoulders": False, "hips": False},
    ])
    assert log["checks"] == 2
    assert log["average"] == 66.7
    assert daily_posture_log([])["average"] == 0.0
