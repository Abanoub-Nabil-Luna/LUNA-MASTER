"""اختبارات luna_desk_stretch — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_desk_stretch import (
    eye_rule20,
    every_x_minutes,
    next_break,
    routine_minutes,
    stretch_balance,
)


def test_routine_minutes():
    assert routine_minutes(["neck_tilt", "shoulder_roll"]) == 1.7
    assert routine_minutes(["wrist_flex"], reps=1) == 0.3
    try:
        routine_minutes([])
        assert False
    except ValueError:
        pass
    try:
        routine_minutes(["headstand"])
        assert False
    except KeyError:
        pass


def test_every_x_minutes():
    assert every_x_minutes(120) == 2
    assert every_x_minutes(59) == 0
    assert every_x_minutes(60) == 1
    try:
        every_x_minutes(60, 0)
        assert False
    except ValueError:
        pass


def test_eye_rule20():
    assert eye_rule20(2) == 6
    assert eye_rule20(0.5) == 1
    assert eye_rule20(0) == 0
    try:
        eye_rule20(-1)
        assert False
    except ValueError:
        pass


def test_stretch_balance():
    missing = stretch_balance(["neck_tilt", "wrist_flex"])
    assert missing == ["shoulders", "back", "eyes"]
    assert stretch_balance([]) == ["neck", "shoulders", "wrists", "back", "eyes"]
    try:
        stretch_balance(["mystery"])
        assert False
    except KeyError:
        pass


def test_next_break():
    assert next_break(0, 120, 60) == 0
    assert next_break(0, 130, 60) == 30
    assert next_break(0, 90, 60) == 30
    try:
        next_break(100, 50, 60)
        assert False
    except ValueError:
        pass
