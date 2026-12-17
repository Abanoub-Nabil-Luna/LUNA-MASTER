"""اختبارات luna_cool_down — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cool_down import (
    breathing_cycles,
    cool_down_total,
    heart_rate_recovery,
    stretch_total,
    walk_minutes,
)


def test_walk_minutes():
    assert walk_minutes("light") == 3
    assert walk_minutes("moderate") == 5
    assert walk_minutes("hard") == 8
    try:
        walk_minutes("sprint")
        assert False
    except ValueError:
        pass


def test_heart_rate_recovery():
    drop, label = heart_rate_recovery(180, 155)
    assert (drop, label) == (25, "good")
    assert heart_rate_recovery(160, 145) == (15, "fair")
    assert heart_rate_recovery(170, 160) == (10, "poor")
    assert heart_rate_recovery(150, 130) == (20, "good")
    try:
        heart_rate_recovery(150, 160)
        assert False
    except ValueError:
        pass


def test_breathing_cycles():
    assert breathing_cycles(2, 20) == 6.0
    assert breathing_cycles(0) == 0.0
    try:
        breathing_cycles(1, 0)
        assert False
    except ValueError:
        pass


def test_stretch_total():
    assert stretch_total(3, 20) == 1.0
    assert stretch_total(0) == 0.0
    assert stretch_total(6, 20) == 2.0
    try:
        stretch_total(3, 0)
        assert False
    except ValueError:
        pass


def test_cool_down_total():
    assert cool_down_total("hard", 3) == 9.0
    assert cool_down_total("light", 0) == 3.0
