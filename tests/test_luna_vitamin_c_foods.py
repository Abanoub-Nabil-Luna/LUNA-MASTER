"""اختبارات luna_vitamin_c_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vitamin_c_foods import (
    best_source,
    day_plan,
    serving_for_target,
    target_met,
    vitc_mg,
)


def test_vitc_mg():
    assert vitc_mg("orange", 100) == 53.0
    assert vitc_mg("kiwi", 100) == 92.0
    assert vitc_mg("orange", 0) == 0.0
    try:
        vitc_mg("banana", 100)
        assert False
    except KeyError:
        pass


def test_target_met():
    assert target_met(75) is True
    assert target_met(74.9) is False
    assert target_met(0) is False
    try:
        target_met(-1)
        assert False
    except ValueError:
        pass


def test_best_source():
    assert best_source() == "bell_pepper"


def test_serving_for_target():
    assert serving_for_target("bell_pepper") == 58.6
    out = serving_for_target("orange")
    assert out == round(75 / 53 * 100, 1)
    try:
        serving_for_target("mango")
        assert False
    except KeyError:
        pass


def test_day_plan():
    total = day_plan([("orange", 100), ("kiwi", 100)])
    assert total == 145.0
    assert day_plan([]) == 0.0
