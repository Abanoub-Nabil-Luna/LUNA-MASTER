"""اختبارات luna_posture_reset — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_posture_reset import (
    hourly_reset_schedule,
    priority_reset,
    reset_minutes,
    reset_streak,
    slump_detector,
)


def test_reset_minutes():
    assert reset_minutes(["chin_tuck", "chest_opener"]) == 30
    assert reset_minutes([]) == 0
    assert "wall_angel" in RESETS
    try:
        reset_minutes(["yoga"])
        assert False
    except KeyError:
        pass
    try:
        reset_minutes("chin_tuck")
        assert False
    except TypeError:
        pass


def test_hourly_reset_schedule():
    assert hourly_reset_schedule(8) == 8
    assert hourly_reset_schedule(0) == 0
    assert hourly_reset_schedule(2.5) == 2
    try:
        hourly_reset_schedule(-1)
        assert False
    except ValueError:
        pass


def test_slump_detector():
    assert slump_detector(45) is True
    assert slump_detector(44) is False
    assert slump_detector(0) is False
    try:
        slump_detector(-1)
        assert False
    except ValueError:
        pass


def test_reset_streak():
    assert reset_streak([True, True, False, True]) == 2
    assert reset_streak([True, True, True]) == 3
    assert reset_streak([]) == 0
    assert reset_streak([False, False]) == 0


def test_priority_reset():
    assert priority_reset(["forward_head"]) == "chin_tuck"
    assert priority_reset(["rounded_shoulders", "tight_chest"]) == "shoulder_blade_squeeze"
    assert priority_reset([]) is None
    assert priority_reset(["unknown"]) is None
