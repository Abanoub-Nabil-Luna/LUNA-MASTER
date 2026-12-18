"""اختبارات luna_omega3_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_omega3_guide import (
    fish_servings,
    omega3_g,
    plant_vs_sea,
    richest,
    weekly_target,
)


def test_omega3_g():
    assert omega3_g("salmon", 100) == 2.3
    assert omega3_g("flaxseed", 50) == 11.4
    assert omega3_g("salmon", 0) == 0.0
    try:
        omega3_g("tuna_steak", 100)
        assert False
    except KeyError:
        pass


def test_weekly_target():
    result = weekly_target(7.0)
    assert result["met"] is True
    assert result["pct"] == 100.0
    result = weekly_target(3.5)
    assert result["pct"] == 50.0
    try:
        weekly_target(-1)
        assert False
    except ValueError:
        pass


def test_fish_servings():
    assert fish_servings("mackerel") == 2
    assert fish_servings("sardines") == 4
    try:
        fish_servings("shrimp")
        assert False
    except KeyError:
        pass


def test_plant_vs_sea():
    groups = plant_vs_sea()
    assert "salmon" in groups["sea"]
    assert "walnuts" in groups["plant"]
    assert "chia" not in groups["sea"]


def test_richest():
    assert richest() == "flaxseed"
