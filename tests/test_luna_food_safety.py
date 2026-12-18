"""اختبارات luna_food_safety — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_food_safety import (
    cook_done_temp,
    is_danger_zone,
    is_fully_cooked,
    max_hours_in_danger,
    storage_check,
)


def test_is_danger_zone():
    assert is_danger_zone(25) is True
    assert is_danger_zone(4) is False
    assert is_danger_zone(61) is False
    assert is_danger_zone(5) is False
    assert is_danger_zone(60) is False


def test_storage_check():
    assert storage_check(4, "fridge") is True
    assert storage_check(6, "fridge") is False
    assert storage_check(-20, "freezer") is True
    assert storage_check(-10, "freezer") is False
    assert storage_check(65, "hot_hold") is True
    assert storage_check(50, "hot_hold") is False
    try:
        storage_check(4, "room")
        assert False
    except ValueError:
        pass


def test_max_hours_in_danger():
    assert max_hours_in_danger(1.5) is True
    assert max_hours_in_danger(2.0) is True
    assert max_hours_in_danger(2.5) is False
    try:
        max_hours_in_danger(-1)
        assert False
    except ValueError:
        pass


def test_cook_done_temp():
    assert cook_done_temp("chicken") == 74.0
    assert cook_done_temp("fish") == 63.0
    try:
        cook_done_temp("pasta")
        assert False
    except KeyError:
        pass


def test_is_fully_cooked():
    assert is_fully_cooked("chicken", 74) is True
    assert is_fully_cooked("chicken", 70) is False
    assert is_fully_cooked("beef", 75) is True
