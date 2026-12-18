"""اختبارات luna_hydration_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hydration_foods import (
    hydration_score,
    ml_equivalent,
    most_hydrating,
    summer_plate,
    water_grams,
)


def test_water_grams():
    assert water_grams("cucumber", 100) == 96.0
    assert water_grams("orange", 200) == 174.0
    assert water_grams("orange", 0) == 0.0
    try:
        water_grams("crackers", 100)
        assert False
    except KeyError:
        pass


def test_hydration_score():
    score = hydration_score({"cucumber": 100, "watermelon": 100})
    assert score == 94.0
    try:
        hydration_score({})
        assert False
    except ValueError:
        pass
    try:
        hydration_score({"crackers": 100})
        assert False
    except KeyError:
        pass


def test_ml_equivalent():
    assert ml_equivalent({"cucumber": 100}) == 96.0
    assert ml_equivalent({"watermelon": 200, "orange": 100}) == 271.0


def test_most_hydrating():
    assert most_hydrating(1) == ["cucumber"]
    assert len(most_hydrating()) == 3
    try:
        most_hydrating(0)
        assert False
    except ValueError:
        pass


def test_summer_plate():
    assert summer_plate() == ["cucumber", "watermelon", "tomato"]
