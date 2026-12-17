"""اختبارات luna_macro_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_macro_split import (
    PRESETS,
    grams_from_calories,
    macro_calories,
    preset_ratios,
    protein_target,
    split_calories,
)


def test_presets():
    assert preset_ratios("balanced") == (40, 30, 30)
    assert preset_ratios("low_carb") == (20, 35, 45)
    assert "endurance" in PRESETS
    try:
        preset_ratios("nope")
        assert False
    except KeyError:
        pass


def test_split_calories():
    out = split_calories(2000, (40, 30, 30))
    assert out == [800.0, 600.0, 600.0]
    assert sum(out) == 2000.0
    try:
        split_calories(2000, (0, 0, 0))
        assert False
    except ValueError:
        pass
    try:
        split_calories(2000, (1, 1))
        assert False
    except ValueError:
        pass


def test_grams_from_calories():
    out = grams_from_calories([800, 600, 450])
    assert out == [200.0, 150.0, 50.0]
    try:
        grams_from_calories([-1, 0, 0])
        assert False
    except ValueError:
        pass


def test_macro_calories():
    assert macro_calories(10, 20, 5) == 145.0
    assert macro_calories(0, 0, 0) == 0.0
    try:
        macro_calories(-1, 0, 0)
        assert False
    except ValueError:
        pass


def test_protein_target():
    assert protein_target(70) == 112.0
    assert protein_target(80, 2.0) == 160.0
    try:
        protein_target(0)
        assert False
    except ValueError:
        pass
