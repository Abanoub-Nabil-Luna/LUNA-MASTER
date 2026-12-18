"""اختبارات luna_egg_recipes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_egg_recipes import (
    boil_minutes,
    egg_day_plan,
    omelette_minutes,
    poached_minutes,
    scramble_minutes,
)


def test_boil_minutes():
    assert boil_minutes("soft") == 6
    assert boil_minutes("medium") == 9
    assert boil_minutes("hard") == 12
    try:
        boil_minutes("raw")
        assert False
    except KeyError:
        pass


def test_omelette_minutes():
    assert omelette_minutes(1) == 5
    assert omelette_minutes(3) == 7
    try:
        omelette_minutes(0)
        assert False
    except ValueError:
        pass


def test_poached_minutes():
    assert poached_minutes() == 3


def test_scramble_minutes():
    assert scramble_minutes(2) == 7
    assert scramble_minutes(2, low_heat=True) == 10
    assert scramble_minutes(5) == 9
    try:
        scramble_minutes(0)
        assert False
    except ValueError:
        pass


def test_egg_day_plan():
    plan = egg_day_plan(2, 7)
    assert plan == {"eggs": 14, "dozens": 1.17}
    try:
        egg_day_plan(0, 7)
        assert False
    except ValueError:
        pass
