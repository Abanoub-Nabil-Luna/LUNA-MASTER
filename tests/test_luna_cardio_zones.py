"""اختبارات luna_cardio_zones — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cardio_zones import (
    max_hr_estimate,
    target_hr,
    hr_trend,
    zone_for_hr,
    zones,
)


def test_zones():
    assert zones(190, 60) == [125, 138, 151, 164, 177]
    assert len(zones(200, 50)) == 5
    try:
        zones(50, 60)
        assert False
    except ValueError:
        pass


def test_zone_for_hr():
    assert zone_for_hr(190, 60, 120) == 1
    assert zone_for_hr(190, 60, 130) == 2
    assert zone_for_hr(190, 60, 180) == 5
    assert zone_for_hr(190, 60, 190) == 5


def test_max_hr_estimate():
    assert max_hr_estimate(30) == 187
    assert max_hr_estimate(60) == 166
    try:
        max_hr_estimate(0)
        assert False
    except ValueError:
        pass


def test_target_hr():
    assert target_hr(190, 60, 0.7) == 151
    assert target_hr(190, 60, 0.0) == 60
    assert target_hr(190, 60, 1.0) == 190
    try:
        target_hr(190, 60, 1.5)
        assert False
    except ValueError:
        pass


def test_hr_trend():
    assert hr_trend([100, 110, 120, 130, 140, 150]) == "up"
    assert hr_trend([150, 140, 130, 120, 110, 100]) == "down"
    assert hr_trend([100, 100, 100, 100]) == "steady"
    try:
        hr_trend([100])
        assert False
    except ValueError:
        pass
