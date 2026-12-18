"""اختبارات luna_overnight_oats — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_overnight_oats import (
    chia_spoons,
    jar_order,
    milk_for_servings,
    oats_for_servings,
    ready_check,
    soak_hours,
)


def test_oats_for_servings():
    assert oats_for_servings(2) == 1.0
    assert oats_for_servings(3) == 1.5
    try:
        oats_for_servings(0)
        assert False
    except ValueError:
        pass


def test_milk_for_servings():
    assert milk_for_servings(2) == 2.0
    assert milk_for_servings(4) == 4.0


def test_chia_spoons():
    assert chia_spoons(2) == 1.0
    assert chia_spoons(4) == 2.0


def test_soak_hours():
    assert soak_hours() == 8


def test_jar_order():
    assert jar_order() == ["milk", "oats", "chia", "toppings"]


def test_ready_check():
    assert ready_check(8) is True
    assert ready_check(7) is False
    assert ready_check(10) is True
    try:
        ready_check(-1)
        assert False
    except ValueError:
        pass
