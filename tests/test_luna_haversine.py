"""اختبارات luna_haversine — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_haversine import (
    bearing_deg,
    compass_label,
    destination_point,
    equirectangular_km,
    haversine_km,
    haversine_m,
    total_path_km,
)


def test_same_point_zero():
    assert haversine_km(30.0, 31.0, 30.0, 31.0) == 0


def test_known_distance_cairo_alex():
    d = haversine_km(31.2467, 29.9315, 30.0444, 31.2357)
    assert 170 < d < 230


def test_meters_consistency():
    km = haversine_km(0, 0, 0, 1)
    m = haversine_m(0, 0, 0, 1)
    assert abs(m - km * 1000) < 1e-6


def test_equator_one_degree():
    d = haversine_km(0, 0, 0, 1)
    assert 110 < d < 112


def test_latitude_range_validation():
    try:
        haversine_km(91, 0, 0, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass
    try:
        haversine_km(0, 181, 0, 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_equirectangular_close_to_haversine_short():
    short = haversine_km(30.0, 31.0, 30.05, 31.05)
    approx = equirectangular_km(30.0, 31.0, 30.05, 31.05)
    assert abs(short - approx) / short < 0.02


def test_bearing_north_east_south_west():
    assert abs(bearing_deg(0, 0, 1, 0)) < 1e-6
    assert abs(bearing_deg(0, 0, 0, 1) - 90) < 1e-6
    assert abs(bearing_deg(1, 0, 0, 0) - 180) < 1e-6
    assert abs(bearing_deg(0, 1, 0, 0) - 270) < 1e-6


def test_compass_labels():
    assert compass_label(0) == "ش"
    assert compass_label(90) == "ق"
    assert compass_label(180) == "ج"
    assert compass_label(270) == "غ"


def test_destination_round_trip():
    dest = destination_point(30.0, 31.0, 45.0, 50.0)
    back = bearing_deg(30.0, 31.0, dest[0], dest[1])
    dist = haversine_km(30.0, 31.0, dest[0], dest[1])
    assert abs(dist - 50.0) < 1e-6
    assert abs(((back - 45.0 + 180) % 360) - 180) < 1e-6


def test_total_path_open_and_closed():
    pts = [(0.0, 0.0), (0.0, 1.0), (0.0, 2.0)]
    open_len = total_path_km(pts)
    closed_len = total_path_km(pts, close=True)
    assert abs(open_len - 2 * 111.2) < 1.0
    assert closed_len > open_len


def test_total_path_needs_two():
    try:
        total_path_km([(0, 0)])
        assert False, "expected ValueError"
    except ValueError:
        pass
