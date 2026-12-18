"""اختبارات luna_posture_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_posture_check import (
    break_interval,
    desk_height,
    posture_score,
    screen_height_rule,
    stretch_reminder,
)


def test_screen_height_rule():
    assert screen_height_rule(100) == 95.0
    assert screen_height_rule(60) == 57.0
    try:
        screen_height_rule(0)
        assert False
    except ValueError:
        pass


def test_desk_height():
    assert desk_height(72) == 70.0
    assert desk_height(65) == 63.0
    try:
        desk_height(-5)
        assert False
    except ValueError:
        pass


def test_break_interval():
    assert break_interval(20) == 0
    assert break_interval(45) == 5
    assert break_interval(90) == 10
    try:
        break_interval(-1)
        assert False
    except ValueError:
        pass


def test_posture_score():
    assert posture_score([]) == 100
    assert posture_score(["slouch"]) == 85
    assert posture_score(["slouch", "chin_poke"]) == 70
    assert posture_score(["slouch"] * 8) == 0
    assert posture_score(["unknown_flag"]) == 100
    try:
        posture_score("slouch")
        assert False
    except TypeError:
        pass


def test_stretch_reminder():
    assert stretch_reminder(70) is True
    assert stretch_reminder(100) is False
    assert stretch_reminder(85) is False
    try:
        stretch_reminder(150)
        assert False
    except ValueError:
        pass
