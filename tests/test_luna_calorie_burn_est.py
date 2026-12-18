"""اختبارات luna_calorie_burn_est — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calorie_burn_est import (
    burn_calories,
    compare_activities,
    intensest_activity,
    total_burn,
)


def test_burn_calories():
    assert burn_calories("walking", 70, 30) == 128.6
    assert burn_calories("yoga", 70, 0) == 0.0
    try:
        burn_calories("dancing", 70, 30)
        assert False
    except KeyError:
        pass
    try:
        burn_calories("walking", 0, 30)
        assert False
    except ValueError:
        pass


def test_total_burn():
    plan = {"walking": 30, "yoga": 30}
    assert total_burn(plan, 70) == 239.1
    try:
        total_burn("x", 70)
        assert False
    except ValueError:
        pass


def test_intensest_activity():
    assert intensest_activity() == "running"


def test_compare_activities():
    comparison = compare_activities(70, 30)
    assert comparison["running"] > comparison["walking"]
    assert len(comparison) == 5
    try:
        compare_activities(-1, 30)
        assert False
    except ValueError:
        pass
