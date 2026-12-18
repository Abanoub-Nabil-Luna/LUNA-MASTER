"""اختبارات luna_weight_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_weight_log import (
    add_entry,
    average,
    change,
    trend,
    weekly_rate,
)


def test_add_entry():
    log = {}
    assert add_entry(log, 1, 80.0) == 80.0
    assert add_entry(log, 8, 79.5) == 79.5
    try:
        add_entry(log, 0, 80.0)
        assert False
    except ValueError:
        pass
    try:
        add_entry(log, 2, -5)
        assert False
    except ValueError:
        pass


def test_change():
    log = {1: 80.0, 8: 79.0, 15: 78.5}
    assert change(log) == -1.5
    try:
        change({1: 80.0})
        assert False
    except ValueError:
        pass


def test_trend():
    assert trend({1: 80.0, 8: 81.0}) == "up"
    assert trend({1: 80.0, 8: 79.0}) == "down"
    assert trend({1: 80.0, 8: 80.0}) == "flat"


def test_average():
    log = {1: 80.0, 8: 79.0}
    assert average(log) == 79.5
    try:
        average({})
        assert False
    except ValueError:
        pass


def test_weekly_rate():
    log = {1: 80.0, 15: 78.0}
    assert weekly_rate(log) == -1.0
    try:
        weekly_rate({1: 80.0, 1: 81.0})
        assert False
    except ValueError:
        pass
