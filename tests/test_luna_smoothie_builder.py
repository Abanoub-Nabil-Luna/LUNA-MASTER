"""اختبارات luna_smoothie_builder — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_smoothie_builder import (
    greens_ratio,
    lightest_combo,
    protein_boost,
    smoothie_calories,
    smoothie_verdict,
)


def test_smoothie_calories():
    out = smoothie_calories(["banana", "milk"])
    assert out == 225
    assert smoothie_calories([]) == 0
    try:
        smoothie_calories(["candy"])
        assert False
    except KeyError:
        pass


def test_smoothie_verdict():
    assert smoothie_verdict(200) == "light"
    assert smoothie_verdict(300) == "balanced"
    assert smoothie_verdict(600) == "heavy"
    try:
        smoothie_verdict(-1)
        assert False
    except ValueError:
        pass


def test_protein_boost():
    base = smoothie_calories(["banana", "milk"])
    assert protein_boost(["banana", "milk"]) == base + 120
    assert protein_boost(["banana"], 2) == 105 + 240
    try:
        protein_boost(["banana"], 0)
        assert False
    except ValueError:
        pass


def test_greens_ratio():
    assert greens_ratio(["spinach", "banana"]) == 0.5
    assert greens_ratio(["banana"]) == 0.0
    assert greens_ratio([]) == 0.0
    assert greens_ratio(["spinach", "spinach", "mango"]) == 0.67


def test_lightest_combo():
    combo = lightest_combo(120)
    assert combo == ["spinach"]
    combo2 = lightest_combo(200)
    assert combo2 == ["spinach", "berries"]
    assert lightest_combo(0) == []
