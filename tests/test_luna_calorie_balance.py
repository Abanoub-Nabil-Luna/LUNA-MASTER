"""اختبارات luna_calorie_balance — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calorie_balance import (
    bmr_mifflin,
    balance_label,
    calorie_balance,
    weekly_balance,
    weight_change_estimate,
)


def test_balance():
    assert calorie_balance(2000, 1800) == 200
    assert calorie_balance(1500, 2000) == -500
    try:
        calorie_balance(-1, 100)
        assert False
    except ValueError:
        pass


def test_label():
    assert balance_label(150) == "surplus"
    assert balance_label(-150) == "deficit"
    assert balance_label(50) == "balanced"
    assert balance_label(0) == "balanced"


def test_weekly():
    assert weekly_balance([100, -100, 200]) == 200
    assert weekly_balance([]) == 0


def test_weight_change():
    assert weight_change_estimate(7700) == 1.0
    assert weight_change_estimate(-7700) == -1.0
    try:
        weight_change_estimate(100, 0)
        assert False
    except ValueError:
        pass


def test_bmr():
    male = bmr_mifflin(70, 175, 30, male=True)
    assert male == 1648.8
    female = bmr_mifflin(60, 165, 30, male=False)
    assert female == 1320.3
    try:
        bmr_mifflin(0, 175, 30)
        assert False
    except ValueError:
        pass
