"""اختبارات luna_water_intake — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_water_intake import (
    GLASS_ML,
    WaterLog,
    daily_progress,
    hydration_reminder,
    weekly_average,
)


def test_log():
    log = WaterLog(goal_glasses=4)
    log.drink()
    log.drink(2)
    assert log.glasses == 3
    assert log.remaining() == 1
    assert log.goal_met() is False
    log.drink()
    assert log.goal_met() is True
    assert log.remaining() == 0
    assert log.total_ml() == 1000
    assert GLASS_ML == 250


def test_log_errors():
    try:
        WaterLog(goal_glasses=0)
        assert False
    except ValueError:
        pass
    log = WaterLog()
    try:
        log.drink(0)
        assert False
    except ValueError:
        pass


def test_reminder():
    assert hydration_reminder(61) is True
    assert hydration_reminder(59) is False
    assert hydration_reminder(60) is True


def test_progress():
    assert daily_progress(4, 8) == 50.0
    assert daily_progress(10, 8) == 100.0
    try:
        daily_progress(-1, 8)
        assert False
    except ValueError:
        pass


def test_weekly():
    assert weekly_average([6, 8, 10]) == 8.0
    assert weekly_average([]) == 0.0
    try:
        weekly_average([-1])
        assert False
    except ValueError:
        pass
