"""اختبارات luna_rice_types — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rice_types import (
    bowl_calories,
    cook_time,
    fiber_comparison,
    rice_info,
    whole_grain_options,
)


def test_rice_info():
    info = rice_info("brown")
    assert info["fiber"] == 1.8
    assert info["cook_min"] == 35
    try:
        rice_info("wild")
        assert False
    except KeyError:
        pass


def test_cook_time():
    assert cook_time("basmati") == 12
    assert cook_time("brown") == 35
    try:
        cook_time("wild")
        assert False
    except KeyError:
        pass


def test_fiber_comparison():
    assert fiber_comparison("brown", "white") == 1.4
    assert fiber_comparison("white", "brown") == -1.4
    assert fiber_comparison("white", "jasmine") == 0.0
    try:
        fiber_comparison("white", "wild")
        assert False
    except KeyError:
        pass


def test_bowl_calories():
    assert bowl_calories("white") == 130
    assert bowl_calories("basmati", 2) == 242
    assert bowl_calories("white", 0) == 0
    try:
        bowl_calories("wild")
        assert False
    except KeyError:
        pass


def test_whole_grain_options():
    assert whole_grain_options() == ["brown"]
