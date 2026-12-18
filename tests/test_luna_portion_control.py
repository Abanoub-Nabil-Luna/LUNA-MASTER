"""اختبارات luna_portion_control — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_portion_control import (
    daily_plate_count,
    hand_portions,
    plate_grams,
    plate_split,
    portion_warning,
)


def test_hand_portions():
    guide = hand_portions()
    assert guide["protein_palm"] == 120
    assert guide["fat_thumb"] == 15
    assert len(guide) == 4


def test_plate_split():
    split = plate_split()
    assert split == {"veg": 0.5, "protein": 0.25, "carbs": 0.25}
    assert abs(sum(split.values()) - 1.0) < 1e-9


def test_plate_grams():
    grams = plate_grams(800)
    assert grams == {"veg": 400.0, "protein": 200.0, "carbs": 200.0}
    try:
        plate_grams(0)
        assert False
    except ValueError:
        pass


def test_portion_warning():
    assert portion_warning(200, 150) == "ok"
    assert portion_warning(300, 150) == "oversized"
    assert portion_warning(50, 150) == "tiny"
    try:
        portion_warning(100, 0)
        assert False
    except ValueError:
        pass


def test_daily_plate_count():
    assert daily_plate_count(2000) == 4
    assert daily_plate_count(1000, 500) == 2
    assert daily_plate_count(0) == 0
    try:
        daily_plate_count(100, 0)
        assert False
    except ValueError:
        pass
