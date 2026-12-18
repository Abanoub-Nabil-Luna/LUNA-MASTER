"""اختبارات luna_calcium_sources — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calcium_sources import (
    calcium_mg,
    daily_target_check,
    dairy_and_non_dairy,
    servings_to_target,
    top_source,
)


def test_calcium_mg():
    assert calcium_mg("milk", 100) == 125.0
    assert calcium_mg("cheese", 50) == 360.5
    assert calcium_mg("kale", 0) == 0.0
    try:
        calcium_mg("soda", 100)
        assert False
    except KeyError:
        pass


def test_daily_target_check():
    result = daily_target_check(1000, 30)
    assert result["target"] == 1000.0
    assert result["met"] is True
    result = daily_target_check(500, 15)
    assert result["target"] == 1300.0
    assert result["met"] is False
    try:
        daily_target_check(500, 0)
        assert False
    except ValueError:
        pass


def test_dairy_and_non_dairy():
    groups = dairy_and_non_dairy()
    assert "milk" in groups["dairy"]
    assert "kale" in groups["non_dairy"]
    assert "cheese" not in groups["non_dairy"]


def test_top_source():
    assert top_source() == "cheese"


def test_servings_to_target():
    assert servings_to_target("cheese", 30) == 2
    assert servings_to_target("milk", 30) == 8
    try:
        servings_to_target("soda", 30)
        assert False
    except KeyError:
        pass
