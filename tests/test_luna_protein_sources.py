"""اختبارات luna_protein_sources — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_protein_sources import (
    cheapest_per_gram,
    meal_protein,
    meal_verdict,
    protein_density,
    protein_g,
)


def test_protein_g():
    assert protein_g("chicken_breast", 100) == 31.0
    assert protein_g("eggs", 100) == 13.0
    assert protein_g("tofu", 0) == 0.0
    try:
        protein_g("gummies", 100)
        assert False
    except KeyError:
        pass


def test_meal_protein():
    out = meal_protein([("chicken_breast", 100), ("lentils", 100)])
    assert out == 40.0
    assert meal_protein([]) == 0.0


def test_meal_verdict():
    assert meal_verdict(30) == "rich"
    assert meal_verdict(15) == "moderate"
    assert meal_verdict(5) == "light"
    try:
        meal_verdict(-1)
        assert False
    except ValueError:
        pass


def test_cheapest_per_gram():
    out = cheapest_per_gram([("tofu", 100), ("tuna", 100)])
    assert out == "tuna"
    assert cheapest_per_gram([]) is None


def test_protein_density():
    assert protein_density("chicken_breast") == 31.0
    assert protein_density("tuna") == 25.0
    try:
        protein_density("cake")
        assert False
    except KeyError:
        pass
