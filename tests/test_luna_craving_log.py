"""اختبارات luna_craving_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_craving_log import (
    delay_strategy,
    log_craving,
    strong_cravings,
    top_craving,
    weekly_pattern,
)


def test_log_craving():
    log = {}
    assert log_craving(log, "chocolate", 5) == 5
    assert log_craving(log, "chocolate", 8) == 8
    assert log_craving(log, "chocolate", 2) == 8
    try:
        log_craving(log, "chips", 11)
        assert False
    except ValueError:
        pass


def test_top_craving():
    log = {"chocolate": 8, "chips": 5}
    assert top_craving(log) == "chocolate"
    try:
        top_craving({})
        assert False
    except ValueError:
        pass


def test_strong_cravings():
    log = {"chocolate": 8, "chips": 5, "cake": 7}
    assert strong_cravings(log) == ["cake", "chocolate"]
    assert strong_cravings(log, 9) == []


def test_delay_strategy():
    assert delay_strategy(2) == "ignore"
    assert delay_strategy(5) == "drink_water"
    assert delay_strategy(7) == "healthy_snack"
    assert delay_strategy(9) == "small_portion"
    try:
        delay_strategy(0)
        assert False
    except ValueError:
        pass


def test_weekly_pattern():
    pattern = weekly_pattern([3, 1, 5, 2])
    assert pattern["total"] == 11
    assert pattern["average"] == 2.8
    assert pattern["peak_day"] == 3
    try:
        weekly_pattern([])
        assert False
    except ValueError:
        pass
