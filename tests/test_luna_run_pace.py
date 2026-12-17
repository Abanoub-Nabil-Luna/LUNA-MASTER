"""اختبارات luna_run_pace — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_run_pace import (
    format_pace,
    pace_seconds_per_km,
    race_time,
    speed_kmh,
    split_times,
)


def test_pace():
    assert pace_seconds_per_km(10, 3000) == 300.0
    assert pace_seconds_per_km(3, 1000) == 333.3
    try:
        pace_seconds_per_km(0, 100)
        assert False
    except ValueError:
        pass


def test_format_pace():
    assert format_pace(300) == "05:00"
    assert format_pace(245) == "04:05"
    assert format_pace(59) == "00:59"
    assert format_pace(3600) == "60:00"


def test_race_time():
    assert race_time(5, 300) == 1500.0
    assert race_time(0.5, 300) == 150.0
    try:
        race_time(-1, 300)
        assert False
    except ValueError:
        pass


def test_split_times():
    assert split_times(5, 300) == [300.0, 600.0, 900.0, 1200.0, 1500.0]
    assert split_times(2.5, 300, 1.0) == [300.0, 600.0, 750.0]
    assert split_times(1, 300) == [300.0]


def test_speed_kmh():
    assert speed_kmh(300) == 12.0
    assert speed_kmh(240) == 15.0
    try:
        speed_kmh(0)
        assert False
    except ValueError:
        pass
