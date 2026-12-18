"""اختبارات luna_iron_sources — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_iron_sources import (
    absorbed,
    best_plant_sources,
    day_plan,
    iron_mg,
    vitamin_c_boost,
)


def test_iron_mg():
    assert iron_mg("spinach", 100) == 2.7
    assert iron_mg("tofu", 200) == 10.8
    assert iron_mg("beef", 0) == 0.0
    try:
        iron_mg("chocolate", 100)
        assert False
    except KeyError:
        pass


def test_absorbed():
    assert absorbed(10, "heme") == 2.5
    assert absorbed(10, "non_heme") == 0.8
    assert absorbed(0) == 0.0
    try:
        absorbed(10, "weird")
        assert False
    except KeyError:
        pass


def test_vitamin_c_boost():
    assert vitamin_c_boost(10, True) == 2.0
    assert vitamin_c_boost(10, False) == 0.8
    try:
        vitamin_c_boost(-1, True)
        assert False
    except ValueError:
        pass


def test_day_plan():
    plan = day_plan({"spinach": 100, "lentils": 100})
    assert plan["total_mg"] == 6.0
    assert plan["absorbed_mg"] == 0.48
    try:
        day_plan({})
        assert False
    except ValueError:
        pass


def test_best_plant_sources():
    assert best_plant_sources()[0] == "pumpkin_seeds"
    assert len(best_plant_sources()) == 5
