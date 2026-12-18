"""اختبارات luna_supplement_schedule — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_supplement_schedule import (
    conflict_check,
    daily_slots,
    morning_or_evening,
    timing_for,
)


def test_timing_for():
    assert timing_for("iron") == "empty_stomach"
    assert timing_for("calcium") == "with_meal"
    try:
        timing_for("creatine")
        assert False
    except KeyError:
        pass


def test_conflict_check():
    assert conflict_check(["iron", "calcium"]) == [("iron", "calcium")]
    assert conflict_check(["iron"]) == []
    assert conflict_check([]) == []
    try:
        conflict_check(["mystery"])
        assert False
    except KeyError:
        pass


def test_daily_slots():
    slots = daily_slots(["iron", "calcium", "omega3"])
    assert slots["empty_stomach"] == ["iron"]
    assert slots["with_meal"] == ["calcium", "omega3"]
    try:
        daily_slots([])
        assert False
    except ValueError:
        pass


def test_morning_or_evening():
    assert morning_or_evening("iron") == "morning"
    assert morning_or_evening("vitamin_d") == "evening"
    assert morning_or_evening("vitamin_c") == "either"
