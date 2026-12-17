"""اختبارات luna_calories_burned — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calories_burned import (
    MET_VALUES,
    burned,
    intensity_band,
    met_value,
    per_km_equivalent,
    session_total,
)


def test_met_value():
    assert met_value("running") == 9.8
    assert "walking" in MET_VALUES
    try:
        met_value("flying")
        assert False
    except KeyError:
        pass


def test_burned():
    out = burned("walking", 30, 70)
    assert out == 128.6
    assert burned("walking", 0, 70) == 0.0
    try:
        burned("walking", -5, 70)
        assert False
    except ValueError:
        pass


def test_session_total():
    total = session_total([("walking", 10), ("yoga", 10)], 70)
    expected = burned("walking", 10, 70) + burned("yoga", 10, 70)
    assert total == expected
    assert session_total([], 70) == 0.0


def test_per_km_equivalent():
    out = per_km_equivalent("running", 30, 70, 5)
    expected = burned("running", 30, 70) / 5
    assert out == expected
    try:
        per_km_equivalent("running", 30, 70, 0)
        assert False
    except ValueError:
        pass


def test_intensity_band():
    assert intensity_band(2.5) == "light"
    assert intensity_band(3.5) == "moderate"
    assert intensity_band(5.9) == "moderate"
    assert intensity_band(9.8) == "vigorous"
    try:
        intensity_band(0)
        assert False
    except ValueError:
        pass
