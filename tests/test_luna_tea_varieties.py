"""اختبارات luna_tea_varieties — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tea_varieties import (
    caffeine_level,
    steep_guide,
    steeps_left,
    temp_f,
)


def test_steep_guide():
    assert steep_guide("green") == (75, 180)
    assert steep_guide("herbal") == (100, 300)
    try:
        steep_guide("oolong")
        assert False
    except KeyError:
        pass


def test_temp_f():
    assert temp_f(75) == 167.0
    assert temp_f(100) == 212.0
    assert temp_f(0) == 32.0
    try:
        temp_f(-300)
        assert False
    except ValueError:
        pass


def test_caffeine_level():
    assert caffeine_level("herbal") == "none"
    assert caffeine_level("black") == "high"
    assert caffeine_level("white") == "low"
    try:
        caffeine_level("rooibos")
        assert False
    except KeyError:
        pass


def test_steeps_left():
    assert steeps_left(0, "green") == 2
    assert steeps_left(1, "green") == 1
    assert steeps_left(5, "green") == 0
    assert steeps_left(0, "herbal") == 0
    try:
        steeps_left(-1, "green")
        assert False
    except ValueError:
        pass
