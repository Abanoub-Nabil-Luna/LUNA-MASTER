"""اختبارات luna_thaw_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_thaw_guide import (
    cold_water_thaw_minutes,
    fastest_safe_method,
    fridge_thaw_hours,
    refreeze_allowed,
    thaw_plan,
)


def test_fridge_thaw_hours():
    assert fridge_thaw_hours("chicken", 1) == 6.0
    assert fridge_thaw_hours("beef", 2) == 10.0
    assert fridge_thaw_hours("fish", 0.5) == 2.0
    try:
        fridge_thaw_hours("pasta", 1)
        assert False
    except KeyError:
        pass
    try:
        fridge_thaw_hours("beef", 0)
        assert False
    except ValueError:
        pass


def test_cold_water_thaw_minutes():
    assert cold_water_thaw_minutes("chicken", 1) == 60
    assert cold_water_thaw_minutes("beef", 0.5) == 30
    try:
        cold_water_thaw_minutes("beef", -1)
        assert False
    except ValueError:
        pass


def test_fastest_safe_method():
    assert fastest_safe_method() == "cold_water"


def test_thaw_plan():
    plan = thaw_plan("fish", 2, "fridge")
    assert plan == {"method": "fridge", "hours": 8.0}
    plan = thaw_plan("fish", 2, "cold_water")
    assert plan == {"method": "cold_water", "minutes": 120}
    try:
        thaw_plan("fish", 2, "microwave")
        assert False
    except ValueError:
        pass


def test_refreeze_allowed():
    assert refreeze_allowed("fridge", True) is True
    assert refreeze_allowed("fridge", False) is False
    assert refreeze_allowed("cold_water", True) is False
    try:
        refreeze_allowed("counter", True)
        assert False
    except ValueError:
        pass
