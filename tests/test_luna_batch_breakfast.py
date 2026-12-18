"""اختبارات luna_batch_breakfast — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_batch_breakfast import (
    batch_calories,
    batch_size,
    prep_days,
    prep_plan,
    week_coverage,
)


def test_batch_size():
    assert batch_size("muffin_eggs") == 12
    assert batch_size("granola_bars") == 10
    try:
        batch_size("croissant")
        assert False
    except KeyError:
        pass


def test_week_coverage():
    assert week_coverage("muffin_eggs") is True
    assert week_coverage("granola_bars") is True
    assert week_coverage("pancake_stack") is True


def test_batch_calories():
    assert batch_calories("muffin_eggs", 2) == 180
    assert batch_calories("granola_bars", 0) == 0
    try:
        batch_calories("muffin_eggs", 13)
        assert False
    except ValueError:
        pass
    try:
        batch_calories("muffin_eggs", -1)
        assert False
    except ValueError:
        pass


def test_prep_days():
    assert prep_days("muffin_eggs") == 12


def test_prep_plan():
    plan = prep_plan(["muffin_eggs", "granola_bars"])
    assert plan[0]["total_calories"] == 1080
    assert plan[1]["total_calories"] == 1200
    try:
        prep_plan([])
        assert False
    except ValueError:
        pass
    try:
        prep_plan(["croissant"])
        assert False
    except KeyError:
        pass
