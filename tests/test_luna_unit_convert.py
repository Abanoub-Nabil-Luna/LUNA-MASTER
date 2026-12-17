"""اختبارات luna_unit_convert — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_unit_convert import (
    area,
    data_size,
    length,
    mass,
    speed,
    temperature,
    time_units,
    units_of,
    volume,
)


def test_length_basic():
    assert abs(length(1, "km", "m") - 1000) < 1e-9
    assert abs(length(100, "cm", "m") - 1) < 1e-9
    assert abs(length(1, "mi", "km") - 1.609344) < 1e-6
    assert abs(length(12, "in", "ft") - 1) < 1e-9


def test_mass_basic():
    assert abs(mass(1, "t", "kg") - 1000) < 1e-9
    assert abs(mass(1000, "g", "kg") - 1) < 1e-9
    assert abs(mass(1, "lb", "oz") - 16) < 1e-6


def test_area_basic():
    assert abs(area(1, "ha", "m2") - 10000) < 1e-6
    assert abs(area(1, "km2", "ha") - 100) < 1e-6


def test_volume_basic():
    assert abs(volume(1, "m3", "l") - 1000) < 1e-9
    assert abs(volume(1, "gal_us", "l") - 3.785411784) < 1e-6


def test_speed_basic():
    assert abs(speed(36, "km/h", "m/s") - 10) < 1e-9
    assert abs(speed(1, "knot", "km/h") - 1.852) < 1e-3


def test_temperature_round_trip():
    assert temperature(100, "c", "f") == 212.0
    assert temperature(32, "f", "c") == 0.0
    assert temperature(0, "c", "k") == 273.15
    c = 25.0
    assert abs(temperature(temperature(c, "c", "f"), "f", "c") - c) < 1e-9


def test_temperature_invalid_unit():
    try:
        temperature(1, "x", "c")
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        temperature(1, "c", "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_unknown_units_raise():
    try:
        length(1, "parsec", "m")
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        mass(1, "kg", "stone")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_data_size_binary_vs_decimal():
    assert data_size(1, "KB", "B", binary=True) == 1024
    assert data_size(1, "KB", "B", binary=False) == 1000
    assert data_size(1024, "KB", "MB", binary=True) == 1


def test_time_units():
    assert time_units(1, "h", "min") == 60
    assert time_units(1, "d", "h") == 24
    assert time_units(2, "w", "d") == 14


def test_units_of_listing():
    assert "m" in units_of("length")
    assert "kg" in units_of("mass")
    try:
        units_of("bogus")
        assert False, "expected ValueError"
    except ValueError:
        pass
