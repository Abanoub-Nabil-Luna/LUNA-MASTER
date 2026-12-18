"""اختبارات luna_meal_prep_plan — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_prep_plan import (
    batch_cooking,
    containers_needed,
    fridge_life_days,
    prep_day_plan,
    prep_minutes,
)


def test_containers_needed():
    assert containers_needed(10, 4) == 3
    assert containers_needed(8, 4) == 2
    assert containers_needed(0, 4) == 0
    try:
        containers_needed(10, 0)
        assert False
    except ValueError:
        pass


def test_prep_minutes():
    assert prep_minutes([30, 45, 15]) == 90
    try:
        prep_minutes([])
        assert False
    except ValueError:
        pass


def test_batch_cooking():
    assert batch_cooking(1, 30) == 30.0
    assert batch_cooking(3, 30) == 42.0
    try:
        batch_cooking(0, 30)
        assert False
    except ValueError:
        pass


def test_fridge_life_days():
    assert fridge_life_days(8) == 4
    assert fridge_life_days(20) == 3
    assert fridge_life_days(30) == 2
    try:
        fridge_life_days(0)
        assert False
    except ValueError:
        pass


def test_prep_day_plan():
    assert prep_day_plan([30, 40, 20], 60) == [30, 20]
    assert prep_day_plan([30], 0) == []
    try:
        prep_day_plan([30], -1)
        assert False
    except ValueError:
        pass
