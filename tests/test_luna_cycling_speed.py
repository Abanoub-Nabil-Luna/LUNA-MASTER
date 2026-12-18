"""اختبارات luna_cycling_speed — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cycling_speed import (
    cadence_gearing,
    climb_grade,
    distance_from_speed,
    speed_kmh,
    vam,
)


def test_speed_kmh():
    assert speed_kmh(30, 60) == 30.0
    assert speed_kmh(10, 30) == 20.0
    try:
        speed_kmh(10, 0)
        assert False
    except ValueError:
        pass


def test_cadence_gearing():
    out = cadence_gearing(50, 25, 90, 2.1)
    expected = 90 * 2 * 2.1 * 60 / 1000
    assert out == round(expected, 2)
    try:
        cadence_gearing(50, 0, 90, 2.1)
        assert False
    except ValueError:
        pass


def test_distance_from_speed():
    assert distance_from_speed(30, 60) == 30.0
    assert distance_from_speed(20, 30) == 10.0
    assert distance_from_speed(20, 0) == 0.0


def test_climb_grade():
    assert climb_grade(100, 1000) == 10.0
    assert climb_grade(0, 1000) == 0.0
    try:
        climb_grade(50, 0)
        assert False
    except ValueError:
        pass


def test_vam():
    assert vam(500, 25) == 1200.0
    assert vam(0, 10) == 0.0
    try:
        vam(500, 0)
        assert False
    except ValueError:
        pass
