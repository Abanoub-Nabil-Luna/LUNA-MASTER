"""اختبارات luna_bedroom_temp — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bedroom_temp import (
    adjust_needed,
    bedding_advice,
    comfort_index,
    night_variance,
    temp_verdict,
)


def test_temp_verdict():
    assert temp_verdict(20) == "ideal"
    assert temp_verdict(16) == "cold"
    assert temp_verdict(25) == "warm"
    try:
        temp_verdict(100)
        assert False
    except ValueError:
        pass


def test_adjust_needed():
    assert adjust_needed(16) == 2.0
    assert adjust_needed(25) == 3.0
    assert adjust_needed(20) == 0.0
    try:
        adjust_needed(-100)
        assert False
    except ValueError:
        pass


def test_comfort_index():
    assert comfort_index(20, 50) == 100
    assert comfort_index(30, 50) == 70
    assert comfort_index(20, 90) == 80
    assert comfort_index(30, 90) == 50
    try:
        comfort_index(20, 150)
        assert False
    except ValueError:
        pass


def test_bedding_advice():
    assert bedding_advice(15) == "warm_duvet"
    assert bedding_advice(20) == "light_blanket"
    assert bedding_advice(26) == "sheet_only"
    try:
        bedding_advice(80)
        assert False
    except ValueError:
        pass


def test_night_variance():
    assert night_variance([20, 21, 19.5]) == 1.5
    assert night_variance([22, 22]) == 0.0
    try:
        night_variance([20])
        assert False
    except ValueError:
        pass
