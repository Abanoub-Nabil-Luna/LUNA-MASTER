"""اختبارات luna_heart_rate_zones — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_heart_rate_zones import (
    heart_rate_zones,
    karvonen_target,
    max_heart_rate,
    minutes_in_zones,
    zone_for_rate,
)


def test_max_rate():
    assert max_heart_rate(30) == 190
    assert max_heart_rate(50) == 170
    try:
        max_heart_rate(0)
        assert False
    except ValueError:
        pass
    try:
        max_heart_rate(150)
        assert False
    except ValueError:
        pass


def test_zones():
    zones = heart_rate_zones(30, resting=60)
    assert zones["zone1"] == (125, 138)
    assert zones["zone5"][1] == 190
    try:
        heart_rate_zones(30, resting=200)
        assert False
    except ValueError:
        pass


def test_zone_for_rate():
    zones = heart_rate_zones(30)
    assert zone_for_rate(130, zones) == "zone1"
    assert zone_for_rate(185, zones) == "zone5"
    assert zone_for_rate(100, zones) is None


def test_karvonen():
    assert karvonen_target(30, 60, 0.5) == 125
    try:
        karvonen_target(30, 60, 1.5)
        assert False
    except ValueError:
        pass


def test_minutes():
    zones = heart_rate_zones(30)
    minutes = minutes_in_zones([130, 131, 160], zones)
    assert minutes == {"zone1": 2, "zone3": 1}
