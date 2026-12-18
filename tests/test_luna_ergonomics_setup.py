"""اختبارات luna_ergonomics_setup — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ergonomics_setup import (
    CHECKLIST_ITEMS,
    chair_height,
    lighting_level,
    monitor_arm_cm,
    posture_break_times,
    setup_checklist,
)


def test_monitor_arm_cm():
    assert monitor_arm_cm(170) == 45.0
    assert monitor_arm_cm(240) == 60.0
    assert monitor_arm_cm(300) == 75.0
    try:
        monitor_arm_cm(0)
        assert False
    except ValueError:
        pass


def test_chair_height():
    assert chair_height(170) == 42.5
    assert chair_height(100) == 25.0
    try:
        chair_height(-1)
        assert False
    except ValueError:
        pass


def test_lighting_level():
    assert lighting_level(10) == 3000
    assert lighting_level(2.5) == 750
    try:
        lighting_level(0)
        assert False
    except ValueError:
        pass


def test_setup_checklist():
    missing = setup_checklist(["monitor_top_at_eye", "feet_flat"])
    assert missing == ["elbows_90", "wrists_neutral", "lumbar_support"]
    assert setup_checklist(list(CHECKLIST_ITEMS)) == []
    assert setup_checklist(["unknown"]) == list(CHECKLIST_ITEMS)
    try:
        setup_checklist("feet_flat")
        assert False
    except TypeError:
        pass


def test_posture_break_times():
    assert posture_break_times(90) == 3
    assert posture_break_times(29) == 0
    assert posture_break_times(30) == 1
    try:
        posture_break_times(-5)
        assert False
    except ValueError:
        pass
