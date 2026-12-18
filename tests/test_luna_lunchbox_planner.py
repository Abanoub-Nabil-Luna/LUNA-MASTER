"""اختبارات luna_lunchbox_planner — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_lunchbox_planner import (
    ITEMS,
    balanced_check,
    box_items,
    calories_total,
    prep_count,
    week_boxes,
)


def test_box_items():
    box = box_items("sandwich", ["fruit", "nuts_pack"])
    assert box == {"main": "sandwich", "sides": ["fruit", "nuts_pack"]}
    try:
        box_items("", [])
        assert False
    except ValueError:
        pass
    try:
        box_items("sandwich", "fruit")
        assert False
    except TypeError:
        pass


def test_week_boxes():
    boxes = week_boxes(["sandwich", "pasta"])
    assert len(boxes) == 5
    assert boxes[0]["main"] == "sandwich"
    assert boxes[2]["main"] == "sandwich"
    assert boxes[1]["main"] == "pasta"
    assert week_boxes(["salad"], 3)[2]["main"] == "salad"
    try:
        week_boxes([])
        assert False
    except ValueError:
        pass


def test_calories_total():
    assert calories_total(["sandwich", "fruit"]) == 480
    assert calories_total([]) == 0
    assert "boiled_egg" in ITEMS
    try:
        calories_total(["burger"])
        assert False
    except KeyError:
        pass


def test_balanced_check():
    assert balanced_check(["sandwich", "fruit"]) is True
    assert balanced_check(["pasta", "salad", "veg_sticks"]) is True
    assert balanced_check(["fruit", "veg_sticks"]) is False
    assert balanced_check(["salad", "fruit"]) is False
    assert balanced_check([]) is False
    assert balanced_check(["mystery"]) is False


def test_prep_count():
    assert prep_count(10, 3) == 4
    assert prep_count(0, 3) == 0
    assert prep_count(9, 3) == 3
    try:
        prep_count(10, 0)
        assert False
    except ValueError:
        pass
