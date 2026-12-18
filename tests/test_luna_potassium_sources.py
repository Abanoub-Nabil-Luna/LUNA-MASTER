"""اختبارات luna_potassium_sources — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_potassium_sources import (
    banana_equivalent,
    blood_pressure_note,
    potassium_mg,
    progress,
    top_food,
)


def test_potassium_mg():
    assert potassium_mg("banana", 100) == 358.0
    assert potassium_mg("spinach", 100) == 558.0
    assert potassium_mg("banana", 0) == 0.0
    try:
        potassium_mg("rice", 100)
        assert False
    except KeyError:
        pass


def test_progress():
    assert progress(1750) == 50
    assert progress(4000) == 100
    assert progress(0) == 0
    try:
        progress(-1)
        assert False
    except ValueError:
        pass


def test_top_food():
    out = top_food([("banana", 100), ("spinach", 100)])
    assert out == "spinach"
    assert top_food([]) is None
    assert top_food([("yogurt", 100)]) == "yogurt"


def test_banana_equivalent():
    out = banana_equivalent(potassium_mg("banana", 118))
    assert out == 1.0
    assert banana_equivalent(0) == 0.0
    try:
        banana_equivalent(-5)
        assert False
    except ValueError:
        pass


def test_blood_pressure_note():
    assert blood_pressure_note(3600) == "supportive"
    out = blood_pressure_note(2100)
    assert out == "moderate"
    assert blood_pressure_note(500) == "low"
