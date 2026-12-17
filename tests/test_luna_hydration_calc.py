"""اختبارات luna_hydration_calc — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hydration_calc import (
    cups_equivalent,
    daily_target,
    exercise_addon,
    progress_log,
    remaining,
)


def test_daily_target():
    assert daily_target(60) == 1980
    assert daily_target(100) == 3300
    try:
        daily_target(0)
        assert False
    except ValueError:
        pass


def test_exercise_addon():
    assert exercise_addon(30, "light") == 120
    assert exercise_addon(30, "moderate") == 210
    assert exercise_addon(20, "high") == 200
    assert exercise_addon(0, "high") == 0
    try:
        exercise_addon(10, "extreme")
        assert False
    except ValueError:
        pass


def test_progress_log():
    assert progress_log(2000, 1000) == 50
    assert progress_log(2000, 2500) == 100
    assert progress_log(2000, 0) == 0
    try:
        progress_log(0, 100)
        assert False
    except ValueError:
        pass


def test_remaining():
    assert remaining(2000, 1500) == 500
    assert remaining(2000, 2500) == 0
    try:
        remaining(-5, 100)
        assert False
    except ValueError:
        pass


def test_cups_equivalent():
    assert cups_equivalent(1000, 250) == 4.0
    assert cups_equivalent(300) == 1.2
    assert cups_equivalent(0) == 0.0
    try:
        cups_equivalent(100, 0)
        assert False
    except ValueError:
        pass
