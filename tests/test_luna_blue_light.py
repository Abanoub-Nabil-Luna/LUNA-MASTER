"""اختبارات luna_blue_light — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_blue_light import (
    exposure_score,
    melatonin_suppression,
    night_mode_effectiveness,
    screen_curfew,
    screen_free_minutes,
)


def test_screen_curfew():
    assert screen_curfew(23) == 22.0
    assert screen_curfew(1) == 0.0
    try:
        screen_curfew(25)
        assert False
    except ValueError:
        pass


def test_melatonin_suppression():
    assert melatonin_suppression(60) == 30.0
    assert melatonin_suppression(60, 0) == 0.0
    assert melatonin_suppression(60, 0.5) == 15.0
    try:
        melatonin_suppression(-1)
        assert False
    except ValueError:
        pass


def test_night_mode_effectiveness():
    assert night_mode_effectiveness(0) == 100
    assert night_mode_effectiveness(1) == 0
    assert night_mode_effectiveness(0.5) == 50
    try:
        night_mode_effectiveness(1.5)
        assert False
    except ValueError:
        pass


def test_screen_free_minutes():
    assert screen_free_minutes(20, 21) == 60
    assert screen_free_minutes(21, 21) == 0
    assert screen_free_minutes(22, 21) == 0
    try:
        screen_free_minutes(25, 21)
        assert False
    except ValueError:
        pass


def test_exposure_score():
    assert exposure_score(0, 0) == 0
    assert exposure_score(2, 50) == 40
    assert exposure_score(10, 500) == 100
