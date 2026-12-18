"""اختبارات luna_pizza_toppings — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pizza_toppings import (
    half_and_half,
    meat_lover,
    overload_warning,
    pizza_calories,
    veggie_count,
)


def test_pizza_calories():
    out = pizza_calories(800, ["mushroom", "olives"])
    assert out == 865
    assert pizza_calories(800, []) == 800
    try:
        pizza_calories(-1, [])
        assert False
    except ValueError:
        pass
    try:
        pizza_calories(800, ["pineapple"])
        assert False
    except KeyError:
        pass


def test_veggie_count():
    assert veggie_count(["mushroom", "olives", "chicken"]) == 2
    assert veggie_count([]) == 0
    assert veggie_count(["pepperoni"]) == 0


def test_meat_lover():
    assert meat_lover(["pepperoni", "onion"]) is True
    assert meat_lover(["chicken"]) is True
    assert meat_lover(["mushroom"]) is False
    assert meat_lover([]) is False


def test_overload_warning():
    assert overload_warning(["m1", "m2", "m3", "m4"]) is False
    assert overload_warning(["mushroom", "olives", "onion", "peppers"]) is True
    assert overload_warning(["mushroom", "olives"]) is False
    try:
        overload_warning([], 0)
        assert False
    except ValueError:
        pass


def test_half_and_half():
    out = half_and_half(["pepperoni"], ["mushroom"])
    assert out == 75.0
    assert half_and_half([], []) == 0.0
