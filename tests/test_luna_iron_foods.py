"""اختبارات luna_iron_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_iron_foods import (
    daily_progress,
    iron_mg,
    meal_iron,
    plant_absorption,
    richest_source,
)


def test_iron_mg():
    assert iron_mg("lentils", 100) == 6.5
    assert iron_mg("spinach", 200) == 5.4
    assert iron_mg("tofu", 0) == 0.0
    try:
        iron_mg("chips", 100)
        assert False
    except KeyError:
        pass


def test_meal_iron():
    total = meal_iron([("lentils", 100), ("spinach", 100)])
    assert total == 9.2
    assert meal_iron([]) == 0.0


def test_plant_absorption():
    assert plant_absorption(10) == 1.8
    out = plant_absorption(10, with_vitc=True)
    assert out == round(10 * 0.18 * 1.3, 3)
    try:
        plant_absorption(-1)
        assert False
    except ValueError:
        pass


def test_daily_progress():
    assert daily_progress(4) == 50
    assert daily_progress(10) == 100
    assert daily_progress(0) == 0
    try:
        daily_progress(1, 0)
        assert False
    except ValueError:
        pass


def test_richest_source():
    assert richest_source() == "pumpkin_seeds"
