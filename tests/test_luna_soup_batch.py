"""اختبارات luna_soup_batch — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_soup_batch import (
    freezer_split,
    fridge_days,
    liters_for_servings,
    portion_plan,
    servings_from_liters,
)


def test_liters_for_servings():
    assert liters_for_servings(5) == 2.0
    assert liters_for_servings(1) == 0.4
    try:
        liters_for_servings(0)
        assert False
    except ValueError:
        pass


def test_servings_from_liters():
    assert servings_from_liters(2.0) == 5
    assert servings_from_liters(0.2) == 0
    try:
        servings_from_liters(-1)
        assert False
    except ValueError:
        pass


def test_fridge_days():
    assert fridge_days() == 3


def test_portion_plan():
    plan = portion_plan(2.0, 3)
    assert plan["servings"] == 5
    assert plan["per_person"] == 1
    assert plan["remainder"] == 2
    try:
        portion_plan(1.0, 0)
        assert False
    except ValueError:
        pass


def test_freezer_split():
    split = freezer_split(1.0)
    assert split["cups"] == 2
    assert split["leftover_liters"] == 0.2
    assert freezer_split(0)["cups"] == 0
