"""اختبارات luna_buffet_strategy — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_buffet_strategy import (
    dessert_room,
    first_plate_advice,
    pace_minutes,
    plate_rounds,
    stop_signal,
)


def test_plate_rounds():
    assert plate_rounds([300, 400], 800) is True
    assert plate_rounds([300, 400], 600) is False
    assert plate_rounds([], 500) is True
    try:
        plate_rounds([-5], 500)
        assert False
    except ValueError:
        pass


def test_first_plate_advice():
    assert first_plate_advice(["salad", "rice"]) == "good_start"
    assert first_plate_advice(["pizza", "fries"]) == "start_with_veg"
    assert first_plate_advice([]) == "empty_plate"


def test_stop_signal():
    assert stop_signal(3, 5) is True
    assert stop_signal(2, 8) is True
    assert stop_signal(2, 5) is False
    try:
        stop_signal(1, 11)
        assert False
    except ValueError:
        pass


def test_dessert_room():
    assert dessert_room(1500) is True
    assert dessert_room(1800) is False
    try:
        dessert_room(-1)
        assert False
    except ValueError:
        pass


def test_pace_minutes():
    assert pace_minutes(1.5) == 90
    assert pace_minutes(0) == 0
    assert pace_minutes(2) == 90
