"""اختبارات luna_stretching_routine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_stretching_routine import (
    cooldown_gap,
    hold_count,
    routine_seconds,
    split_by_side,
    stretch_plan,
)


def test_routine_seconds():
    assert routine_seconds("pre") == 100
    assert routine_seconds("post") == 160
    try:
        routine_seconds("mid")
        assert False
    except ValueError:
        pass


def test_hold_count():
    assert hold_count("pre") == 100
    assert hold_count("pre", 2) == 200
    try:
        hold_count("pre", 0)
        assert False
    except ValueError:
        pass


def test_split_by_side():
    assert split_by_side({"hamstring": 30}) == 60.0
    try:
        split_by_side("x")
        assert False
    except ValueError:
        pass


def test_cooldown_gap():
    assert cooldown_gap(100, 180) is True
    assert cooldown_gap(120, 180) is False
    try:
        cooldown_gap(100, 0)
        assert False
    except ValueError:
        pass


def test_stretch_plan():
    plan = stretch_plan("pre", 1)
    assert plan == ["leg_swing", "arm_circle"]
    assert stretch_plan("pre", 0) == []
    try:
        stretch_plan("pre", -1)
        assert False
    except ValueError:
        pass
