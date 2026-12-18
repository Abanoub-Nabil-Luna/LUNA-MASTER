"""اختبارات luna_potassium_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_potassium_foods import (
    banana_equivalent,
    daily_total,
    potassium_mg,
    ranked_sources,
    target_check,
)


def test_potassium_mg():
    assert potassium_mg("banana", 100) == 358.0
    assert potassium_mg("orange", 200) == 362.0
    assert potassium_mg("banana", 0) == 0.0
    try:
        potassium_mg("chips", 100)
        assert False
    except KeyError:
        pass


def test_daily_total():
    foods = {"banana": 120, "spinach": 100}
    assert daily_total(foods) == 987.6
    try:
        daily_total({})
        assert False
    except ValueError:
        pass


def test_target_check():
    result = target_check(3500)
    assert result["met"] is True
    assert result["gap"] == 0.0
    result = target_check(1750)
    assert result["pct"] == 50.0
    assert result["gap"] == 1750.0
    try:
        target_check(-1)
        assert False
    except ValueError:
        pass


def test_banana_equivalent():
    assert banana_equivalent(429.6) == 1.0
    assert banana_equivalent(0) == 0.0
    try:
        banana_equivalent(-5)
        assert False
    except ValueError:
        pass


def test_ranked_sources():
    ranked = ranked_sources()
    assert ranked[0][0] == "white_beans"
    assert ranked[-1][0] == "orange"
    assert len(ranked) == 6
