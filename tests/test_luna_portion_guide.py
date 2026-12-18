"""اختبارات luna_portion_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_portion_guide import (
    grams_for_macros,
    plate_visual,
    portion_for,
    servings_adjust,
)


def test_portion_for():
    assert portion_for("palm") == {"protein_g": 30}
    assert portion_for("fist") == {"carbs_g": 40}
    try:
        portion_for("elbow")
        assert False
    except KeyError:
        pass


def test_grams_for_macros():
    grams = grams_for_macros(2000)
    assert grams["protein"] == 150.0
    assert grams["carbs"] == 225.0
    assert grams["fat"] == 55.6
    try:
        grams_for_macros(2000, {"protein": 0.5, "carbs": 0.5, "fat": 0.5})
        assert False
    except ValueError:
        pass


def test_plate_visual():
    assert plate_visual(50, 25, 25) == "good"
    assert plate_visual(30, 40, 30) == "ok"
    assert plate_visual(10, 50, 40) == "low_veg"
    try:
        plate_visual(0, 0, 0)
        assert False
    except ValueError:
        pass


def test_servings_adjust():
    assert servings_adjust(3, "rest") == 2.4
    assert servings_adjust(3, "normal") == 3.0
    assert servings_adjust(3, "training") == 3.6
    try:
        servings_adjust(3, "sprint")
        assert False
    except KeyError:
        pass
