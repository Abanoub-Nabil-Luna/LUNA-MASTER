"""اختبارات luna_pasta_portions — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pasta_portions import (
    boil_minutes,
    cooked_grams,
    dry_grams,
    sauce_ratio,
    water_liters,
)


def test_dry_grams():
    assert dry_grams(2) == 160
    assert dry_grams(4) == 320
    try:
        dry_grams(0)
        assert False
    except ValueError:
        pass


def test_cooked_grams():
    assert cooked_grams(2) == 320
    assert cooked_grams(1) == 160


def test_boil_minutes():
    assert boil_minutes(100) == 8.0
    assert boil_minutes(200) == 16.0
    assert boil_minutes(50) == 4.0
    try:
        boil_minutes(0)
        assert False
    except ValueError:
        pass


def test_water_liters():
    assert water_liters(80) == 1.0
    assert water_liters(400) == 4.0
    try:
        water_liters(-1)
        assert False
    except ValueError:
        pass


def test_sauce_ratio():
    assert sauce_ratio(2) == 120.0
    assert sauce_ratio(3, 50) == 150.0
    try:
        sauce_ratio(0)
        assert False
    except ValueError:
        pass
