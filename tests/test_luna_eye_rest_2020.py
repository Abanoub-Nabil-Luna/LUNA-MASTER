"""اختبارات luna_eye_rest_2020 — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_eye_rest_2020 import (
    daily_rest_summary,
    look_distance_meters,
    rest_due,
    rest_seconds,
    rests_in,
)


def test_rest_due():
    assert rest_due(40) is True
    assert rest_due(41) is False
    assert rest_due(0) is False
    try:
        rest_due(-5)
        assert False
    except ValueError:
        pass


def test_rests_in():
    assert rests_in(120) == 6
    assert rests_in(119) == 5
    assert rests_in(10) == 0


def test_rest_seconds():
    assert rest_seconds() == 20


def test_look_distance_meters():
    assert look_distance_meters() == 6.1


def test_daily_rest_summary():
    summary = daily_rest_summary(120)
    assert summary["rests"] == 6
    assert summary["rest_minutes"] == 2.0
    assert summary["distance_m"] == 6.1
