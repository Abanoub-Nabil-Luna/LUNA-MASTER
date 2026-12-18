"""اختبارات luna_vitamin_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_vitamin_check import (
    best_food_for,
    day_coverage,
    deficient,
    pct_of_rda,
    rda,
)


def test_rda():
    assert rda("vitamin_c") == 90.0
    assert rda("iron") == 18.0
    try:
        rda("vitamin_z")
        assert False
    except KeyError:
        pass


def test_pct_of_rda():
    assert pct_of_rda("vitamin_c", 45) == 50.0
    assert pct_of_rda("vitamin_c", 200) == 100.0
    assert pct_of_rda("vitamin_c", 0) == 0.0
    try:
        pct_of_rda("vitamin_c", -1)
        assert False
    except ValueError:
        pass


def test_day_coverage():
    intakes = {"vitamin_c": 90, "iron": 9}
    coverage = day_coverage(intakes)
    assert coverage["vitamin_c"] == 100.0
    assert coverage["iron"] == 50.0
    try:
        day_coverage({})
        assert False
    except ValueError:
        pass


def test_deficient():
    intakes = {"vitamin_c": 20, "iron": 18}
    assert deficient(intakes) == ["vitamin_c"]
    assert deficient({"iron": 18}) == []


def test_best_food_for():
    assert best_food_for("vitamin_c") == "citrus"
    assert best_food_for("calcium") == "milk"
    try:
        best_food_for("vitamin_z")
        assert False
    except KeyError:
        pass
