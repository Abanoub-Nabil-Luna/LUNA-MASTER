"""اختبارات luna_fitness_score — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_fitness_score import (
    bmi,
    bmi_category,
    cardio_score,
    composite,
    flexibility_score,
    strength_score,
)


def test_bmi():
    assert bmi(70, 1.75) == 22.9
    try:
        bmi(0, 1.75)
        assert False
    except ValueError:
        pass


def test_bmi_category():
    assert bmi_category(17.0) == "underweight"
    assert bmi_category(22.9) == "normal"
    assert bmi_category(27.0) == "overweight"
    assert bmi_category(35.0) == "obese"
    try:
        bmi_category(0)
        assert False
    except ValueError:
        pass


def test_cardio_score():
    assert cardio_score(60) == 100.0
    assert cardio_score(80) == 50.0
    assert cardio_score(100) == 0.0
    assert cardio_score(40) == 100.0
    try:
        cardio_score(0)
        assert False
    except ValueError:
        pass


def test_strength_score():
    assert strength_score(20, 30) == 50.0
    assert strength_score(40, 60) == 100.0
    assert strength_score(80, 120) == 100.0
    assert strength_score(0, 0) == 0.0


def test_flexibility_score():
    assert flexibility_score(0) == 50.0
    assert flexibility_score(25) == 100.0
    assert flexibility_score(-10) == 30.0
    assert flexibility_score(100) == 100.0


def test_composite():
    assert composite(100, 50, 50) == 70.0
    assert composite(0, 0, 0) == 0.0
    try:
        composite(120, 50, 50)
        assert False
    except ValueError:
        pass
