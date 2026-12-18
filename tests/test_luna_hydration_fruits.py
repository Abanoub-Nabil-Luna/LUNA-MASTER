"""اختبارات luna_hydration_fruits — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hydration_fruits import (
    dry_vs_juicy,
    hydration_rank,
    hydrating_enough,
    snack_hydration,
    water_grams,
)


def test_water_grams():
    assert water_grams("watermelon", 100) == 92.0
    assert water_grams("cucumber", 100) == 96.0
    assert water_grams("banana", 0) == 0.0
    try:
        water_grams("dates", 100)
        assert False
    except KeyError:
        pass


def test_hydration_rank():
    ranked = hydration_rank()
    assert ranked[0][0] == "cucumber"
    assert ranked[-1][0] == "banana"
    assert len(ranked) == 6


def test_snack_hydration():
    out = snack_hydration([("watermelon", 100), ("orange", 100)])
    assert out == 179.0
    assert snack_hydration([]) == 0.0


def test_hydrating_enough():
    assert hydrating_enough("watermelon", 150) is True
    assert hydrating_enough("banana", 100) is False
    assert hydrating_enough("grapes", 100) is False


def test_dry_vs_juicy():
    assert dry_vs_juicy("watermelon") == "juicy"
    assert dry_vs_juicy("orange") == "juicy"
    assert dry_vs_juicy("grapes") == "dry"
    assert dry_vs_juicy("banana") == "dry"
    try:
        dry_vs_juicy("durian")
        assert False
    except KeyError:
        pass
