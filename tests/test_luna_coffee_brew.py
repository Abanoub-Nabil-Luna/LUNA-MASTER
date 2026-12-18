"""اختبارات luna_coffee_brew — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_coffee_brew import (
    brew_time,
    coffee_grams,
    cups_from_water,
    grind_size,
    water_for,
)


def test_coffee_grams():
    assert coffee_grams(15, 300) == 20.0
    assert coffee_grams(17, 340) == 20.0
    assert coffee_grams(15, 0) == 0.0
    try:
        coffee_grams(0, 300)
        assert False
    except ValueError:
        pass


def test_water_for():
    assert water_for(20, 15) == 300.0
    assert water_for(0, 15) == 0.0
    try:
        water_for(20, 0)
        assert False
    except ValueError:
        pass


def test_brew_time():
    assert brew_time("espresso") == 30
    assert brew_time("french_press") == 240
    try:
        brew_time("cold_brew")
        assert False
    except KeyError:
        pass


def test_grind_size():
    assert grind_size("french_press") == "coarse"
    assert grind_size("espresso") == "fine"
    try:
        grind_size("moka")
        assert False
    except KeyError:
        pass


def test_cups_from_water():
    assert cups_from_water(1000, 250) == 4
    assert cups_from_water(1100, 250) == 4
    assert cups_from_water(0) == 0
    try:
        cups_from_water(500, 0)
        assert False
    except ValueError:
        pass
