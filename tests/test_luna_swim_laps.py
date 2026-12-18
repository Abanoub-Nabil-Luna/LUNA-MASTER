"""اختبارات luna_swim_laps — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_swim_laps import (
    POOL_LENGTHS,
    laps_distance,
    laps_for_distance,
    pace_per_100,
    pool_length,
    split_session,
)


def test_pool_length():
    assert pool_length("25m") == 25
    assert pool_length("50m") == 50
    assert "25yd" in POOL_LENGTHS
    try:
        pool_length("100m")
        assert False
    except KeyError:
        pass


def test_laps_distance():
    assert laps_distance(8, "25m") == 200.0
    assert laps_distance(4, "50m") == 200.0
    assert laps_distance(0, "25m") == 0.0
    try:
        laps_distance(-1, "25m")
        assert False
    except ValueError:
        pass


def test_laps_for_distance():
    assert laps_for_distance(100, "25m") == 4
    assert laps_for_distance(110, "25m") == 5
    assert laps_for_distance(100, "50m") == 2
    try:
        laps_for_distance(0, "25m")
        assert False
    except ValueError:
        pass


def test_pace_per_100():
    assert pace_per_100(100, 90) == 90.0
    assert pace_per_100(200, 240) == 120.0
    try:
        pace_per_100(0, 90)
        assert False
    except ValueError:
        pass


def test_split_session():
    assert split_session(10, 3) == [4, 3, 3]
    assert sum(split_session(7, 2)) == 7
    assert split_session(0, 2) == [0, 0]
    try:
        split_session(10, 0)
        assert False
    except ValueError:
        pass
