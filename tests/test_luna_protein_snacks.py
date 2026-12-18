"""اختبارات luna_protein_snacks — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_protein_snacks import (
    best_snack,
    daily_snack_calories,
    protein_gap,
    protein_ratio,
    ranking_by_efficiency,
)


def test_protein_ratio():
    assert protein_ratio("greek_yogurt") == 15.0
    assert protein_ratio("beef_jerky") == 12.5
    try:
        protein_ratio("chips")
        assert False
    except KeyError:
        pass


def test_best_snack():
    assert best_snack() == "protein_shake"


def test_daily_snack_calories():
    assert daily_snack_calories(["boiled_eggs", "beef_jerky"]) == 220
    assert daily_snack_calories([]) == 0
    try:
        daily_snack_calories(["cake"])
        assert False
    except KeyError:
        pass


def test_protein_gap():
    assert protein_gap(30, ["protein_shake"]) == 5.0
    assert protein_gap(20, ["protein_shake"]) == 0.0
    assert protein_gap(0, []) == 0.0
    try:
        protein_gap(-1, [])
        assert False
    except ValueError:
        pass


def test_ranking_by_efficiency():
    ranked = ranking_by_efficiency()
    assert ranked[0][0] == "beef_jerky"
    assert ranked[-1][0] == "edamame"
    assert len(ranked) == 6
