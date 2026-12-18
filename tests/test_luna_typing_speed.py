"""اختبارات luna_typing_speed — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_typing_speed import (
    accuracy,
    net_wpm,
    practice_goal,
    speed_label,
    wpm,
)


def test_wpm():
    assert wpm(250, 1) == 50.0
    assert wpm(300, 2) == 30.0
    try:
        wpm(100, 0)
        assert False
    except ValueError:
        pass


def test_accuracy():
    assert accuracy(100, 5) == 95.0
    assert accuracy(100, 0) == 100.0
    try:
        accuracy(10, 11)
        assert False
    except ValueError:
        pass


def test_net_wpm():
    assert net_wpm(250, 1, 25) == 47.5
    assert net_wpm(250, 1, 0) == 50.0


def test_speed_label():
    assert speed_label(20) == "beginner"
    assert speed_label(40) == "average"
    assert speed_label(60) == "fast"
    assert speed_label(100) == "pro"
    try:
        speed_label(-1)
        assert False
    except ValueError:
        pass


def test_practice_goal():
    plan = practice_goal(40, 60, 4)
    assert plan == {"per_week": 5.0, "target": 60.0}
    try:
        practice_goal(60, 40, 4)
        assert False
    except ValueError:
        pass
