"""اختبارات luna_cycling_distance — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cycling_distance import (
    average_speed,
    calories_burned,
    longest_ride,
    weekly_distance,
    wheel_revolutions,
)


def test_wheel_revolutions():
    assert wheel_revolutions(2.1) == 1000
    assert wheel_revolutions(0) == 0
    try:
        wheel_revolutions(-1)
        assert False
    except ValueError:
        pass


def test_average_speed():
    assert average_speed(20, 60) == 20.0
    assert average_speed(15, 30) == 30.0
    try:
        average_speed(10, 0)
        assert False
    except ValueError:
        pass


def test_calories_burned():
    assert calories_burned(20, 70) == 840.0
    assert calories_burned(0, 70) == 0.0
    try:
        calories_burned(10, 0)
        assert False
    except ValueError:
        pass


def test_weekly_distance():
    assert weekly_distance([10, 20, 15]) == 45.0
    try:
        weekly_distance([])
        assert False
    except ValueError:
        pass


def test_longest_ride():
    assert longest_ride([10, 30, 20]) == 30.0
    try:
        longest_ride([])
        assert False
    except ValueError:
        pass
