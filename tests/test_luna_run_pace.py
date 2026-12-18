"""اختبارات luna_run_pace — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_run_pace import (
    estimated_time,
    pace_display,
    pace_sec_per_km,
    race_prediction,
    speed_kmh,
)


def test_pace_sec_per_km():
    assert pace_sec_per_km(10, 50) == 300.0
    assert pace_sec_per_km(5, 25) == 300.0
    try:
        pace_sec_per_km(0, 30)
        assert False
    except ValueError:
        pass


def test_pace_display():
    assert pace_display(10, 50) == "5:00"
    assert pace_display(5, 27.5) == "5:30"


def test_speed_kmh():
    assert speed_kmh(10, 60) == 10.0
    assert speed_kmh(12, 60) == 12.0
    try:
        speed_kmh(10, 0)
        assert False
    except ValueError:
        pass


def test_estimated_time():
    assert estimated_time(10, 300) == 50.0
    assert estimated_time(0, 300) == 0.0
    try:
        estimated_time(5, 0)
        assert False
    except ValueError:
        pass


def test_race_prediction():
    assert race_prediction(5, 25, 10) == 50.0
    assert race_prediction(5, 25, 21.1) == 105.5
