"""اختبارات luna_macro_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_macro_split import (
    macro_grams,
    macro_summary,
    meal_split,
    protein_target,
    validate_ratios,
)


def test_validate_ratios():
    assert validate_ratios({"protein": 0.3, "carbs": 0.45, "fat": 0.25}) is True
    assert validate_ratios({"protein": 0.5, "carbs": 0.5, "fat": 0.5}) is False
    try:
        validate_ratios({"protein": 0.5})
        assert False
    except ValueError:
        pass


def test_macro_grams():
    grams = macro_grams(2000)
    assert grams["protein"] == 150.0
    assert grams["carbs"] == 225.0
    assert grams["fat"] == 55.6
    try:
        macro_grams(2000, {"protein": 1.0, "carbs": 1.0, "fat": 1.0})
        assert False
    except ValueError:
        pass


def test_protein_target():
    assert protein_target(70) == 112.0
    assert protein_target(70, 2.0) == 140.0
    try:
        protein_target(0)
        assert False
    except ValueError:
        pass


def test_meal_split():
    assert meal_split(2000, 4) == 500.0
    assert meal_split(2000, 3) == 666.7
    try:
        meal_split(2000, 0)
        assert False
    except ValueError:
        pass


def test_macro_summary():
    summary = macro_summary(2000, 70)
    assert summary["protein"] == 150.0
    assert summary["protein_target"] == 112.0
