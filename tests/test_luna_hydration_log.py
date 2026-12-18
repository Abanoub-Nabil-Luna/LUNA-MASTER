"""اختبارات luna_hydration_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hydration_log import (
    daily_report,
    first_hour,
    log_cup,
    spread_hours,
    total_ml,
)


def test_log_cup():
    log = {}
    assert log_cup(log, 8) == 1
    assert log_cup(log, 8, 2) == 3
    try:
        log_cup(log, 24)
        assert False
    except ValueError:
        pass
    try:
        log_cup(log, 8, 0)
        assert False
    except ValueError:
        pass


def test_total_ml():
    log = {8: 2, 12: 1}
    assert total_ml(log) == 750
    assert total_ml({}) == 0


def test_first_hour():
    log = {8: 1, 14: 2}
    assert first_hour(log) == 8
    try:
        first_hour({})
        assert False
    except ValueError:
        pass


def test_spread_hours():
    log = {8: 1, 14: 2, 20: 1}
    assert spread_hours(log) == 12
    log2 = {5: 1}
    assert spread_hours(log2) == 0


def test_daily_report():
    log = {8: 2, 12: 2, 16: 2, 20: 2}
    report = daily_report(log, 2000)
    assert report["total_ml"] == 2000
    assert report["pct"] == 100.0
    assert report["met"] is True
    try:
        daily_report(log, 0)
        assert False
    except ValueError:
        pass
