"""اختبارات luna_recovery_time — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_recovery_time import (
    base_hours,
    hours_until_ready,
    readiness_score,
    rest_recommendation,
    sleep_adjustment,
)


def test_base_hours():
    assert base_hours(10) == 24.0
    assert base_hours(5) == 12.0
    assert base_hours(0) == 0.0
    try:
        base_hours(11)
        assert False
    except ValueError:
        pass


def test_sleep_adjustment():
    assert sleep_adjustment(20, 8) == 20.0
    out = sleep_adjustment(20, 6)
    assert out == 21.0
    try:
        sleep_adjustment(20, 0)
        assert False
    except ValueError:
        pass


def test_readiness_score():
    assert readiness_score(8, 0, 10) == 100
    assert readiness_score(4, 10, 0) == 20
    try:
        readiness_score(8, 11, 5)
        assert False
    except ValueError:
        pass


def test_rest_recommendation():
    assert rest_recommendation(90) == "full_training"
    assert rest_recommendation(60) == "light_training"
    assert rest_recommendation(20) == "rest"
    try:
        rest_recommendation(150)
        assert False
    except ValueError:
        pass


def test_hours_until_ready():
    assert hours_until_ready(100, 4) == 25.0
    assert hours_until_ready(0) == 0.0
    assert hours_until_ready(150, 4) == 25.0
    try:
        hours_until_ready(50, 0)
        assert False
    except ValueError:
        pass
