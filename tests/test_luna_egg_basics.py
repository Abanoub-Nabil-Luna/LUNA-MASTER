"""اختبارات luna_egg_basics — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_egg_basics import (
    eggs_calories,
    eggs_protein,
    float_test,
    freshness_check,
    weekly_dozens,
)


def test_eggs_calories():
    assert eggs_calories(2) == 156.0
    assert eggs_calories(0) == 0.0
    try:
        eggs_calories(-1)
        assert False
    except ValueError:
        pass


def test_eggs_protein():
    assert eggs_protein(2) == 12.6
    assert eggs_protein(0) == 0.0


def test_freshness_check():
    assert freshness_check(7) == "fresh"
    assert freshness_check(28) == "fresh"
    assert freshness_check(32) == "use_soon"
    assert freshness_check(40) == "discard"
    try:
        freshness_check(-1)
        assert False
    except ValueError:
        pass


def test_float_test():
    result = float_test(10)
    assert result == {"days": 10, "verdict": "fresh"}


def test_weekly_dozens():
    assert weekly_dozens(2) == 1.17
    assert weekly_dozens(12) == 7.0
    assert weekly_dozens(0) == 0.0
