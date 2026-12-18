"""اختبارات luna_sleep_hygiene — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sleep_hygiene import (
    caffeine_cutoff_hour,
    consistency,
    hygiene_score,
    bedroom_recommendations,
    wind_down_minutes,
)


def test_hygiene_score():
    all_habits = ["consistent_schedule", "dark_room", "cool_room", "no_caffeine_late", "no_screens_before"]
    assert hygiene_score(all_habits) == 100
    assert hygiene_score([]) == 0
    assert hygiene_score(["consistent_schedule", "dark_room"]) == 40
    try:
        hygiene_score("dark_room")
        assert False
    except TypeError:
        pass


def test_caffeine_cutoff_hour():
    assert caffeine_cutoff_hour(23) == 17
    assert caffeine_cutoff_hour(5) == 23
    assert caffeine_cutoff_hour(10) == 4
    try:
        caffeine_cutoff_hour(25)
        assert False
    except ValueError:
        pass


def test_wind_down_minutes():
    assert wind_down_minutes(30) == 30
    assert wind_down_minutes(10) == 45
    try:
        wind_down_minutes(0)
        assert False
    except ValueError:
        pass


def test_bedroom_recommendations():
    assert bedroom_recommendations(100) == []
    assert bedroom_recommendations(90) == ["dark_room"]
    assert bedroom_recommendations(50) == ["dark_room", "cool_room"]
    try:
        bedroom_recommendations(150)
        assert False
    except ValueError:
        pass


def test_consistency():
    assert consistency([23, 23.5, 22.5]) == 1.0
    assert consistency([23, 23]) == 0.0
    try:
        consistency([23])
        assert False
    except ValueError:
        pass
