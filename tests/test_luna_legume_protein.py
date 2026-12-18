"""اختبارات luna_legume_protein — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_legume_protein import (
    bowl_nutrition,
    complete_protein_tip,
    fastest_legume,
    legume_info,
    protein_per_calorie,
)


def test_legume_info():
    info = legume_info("lentils")
    assert info["protein"] == 9.0
    assert info["cook_min"] == 25
    try:
        legume_info("peas")
        assert False
    except KeyError:
        pass


def test_protein_per_calorie():
    assert protein_per_calorie("lentils") == 7.8
    assert protein_per_calorie("fava") == 6.9
    try:
        protein_per_calorie("peas")
        assert False
    except KeyError:
        pass


def test_fastest_legume():
    assert fastest_legume() == "lentils"


def test_bowl_nutrition():
    nutrition = bowl_nutrition("lentils", 2)
    assert nutrition["protein"] == 18.0
    assert nutrition["fiber"] == 15.8
    assert bowl_nutrition("lentils", 0)["protein"] == 0.0
    try:
        bowl_nutrition("peas")
        assert False
    except KeyError:
        pass


def test_complete_protein_tip():
    assert complete_protein_tip("lentils") == "pair_with_grain"
    try:
        complete_protein_tip("peas")
        assert False
    except KeyError:
        pass
