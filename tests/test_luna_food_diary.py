"""اختبارات luna_food_diary — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_food_diary import (
    add_meal,
    calorie_report,
    day_total,
    heaviest_slot,
    slot_calories,
)


def make_diary():
    diary = {}
    add_meal(diary, "breakfast", "eggs", 200)
    add_meal(diary, "lunch", "rice", 400)
    add_meal(diary, "snack", "apple", 80)
    return diary


def test_add_meal():
    diary = {}
    add_meal(diary, "breakfast", "eggs", 200)
    assert len(diary["breakfast"]) == 1
    try:
        add_meal(diary, "brunch", "cake", 300)
        assert False
    except ValueError:
        pass
    try:
        add_meal(diary, "snack", "cake", -10)
        assert False
    except ValueError:
        pass


def test_slot_calories():
    diary = make_diary()
    assert slot_calories(diary, "breakfast") == 200.0
    assert slot_calories(diary, "dinner") == 0.0


def test_day_total():
    diary = make_diary()
    assert day_total(diary) == 680.0
    assert day_total({}) == 0.0


def test_heaviest_slot():
    diary = make_diary()
    assert heaviest_slot(diary) == "lunch"
    try:
        heaviest_slot({})
        assert False
    except ValueError:
        pass


def test_calorie_report():
    diary = make_diary()
    report = calorie_report(diary)
    assert report["total"] == 680.0
    assert report["lunch"] == 400.0
    assert report["dinner"] == 0.0
