"""اختبارات luna_walking_meetings — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_walking_meetings import (
    meeting_type_suitability,
    outdoor_ok,
    steps_burned,
    walk_distance,
    weekly_plan,
)


def test_walk_distance():
    assert walk_distance(60) == 4.5
    assert walk_distance(30) == 2.25
    assert walk_distance(0) == 0.0
    try:
        walk_distance(10, 0)
        assert False
    except ValueError:
        pass


def test_steps_burned():
    out = steps_burned(30, 2)
    assert out["steps"] == 2850
    assert out["calories_per_person"] == 120.0
    assert out["participants"] == 2
    try:
        steps_burned(30, 0)
        assert False
    except ValueError:
        pass


def test_meeting_type_suitability():
    assert meeting_type_suitability(["brainstorm", "checkin"]) == "walking_ok"
    assert meeting_type_suitability(["presentation"]) == "needs_screen"
    assert meeting_type_suitability([]) == "unknown"
    assert meeting_type_suitability(["review"]) == "walking_ok"


def test_weekly_plan():
    assert weekly_plan([30, 45]) == {"sessions": 2, "total_minutes": 75}
    assert weekly_plan([]) == {"sessions": 0, "total_minutes": 0}


def test_outdoor_ok():
    assert outdoor_ok(22, 0) is True
    assert outdoor_ok(5, 1.5) is True
    assert outdoor_ok(40, 0) is False
    assert outdoor_ok(22, 5) is False
    try:
        outdoor_ok(22, -1)
        assert False
    except ValueError:
        pass
