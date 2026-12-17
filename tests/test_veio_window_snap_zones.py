# -*- coding: utf-8 -*-
"""اختبارات مناطق المحاذاة (veio_window_snap_zones) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_window_snap_zones.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_window_snap_zones", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_edge_value(mod):
    assert mod.EDGE == 20


def test_left_zone(mod):
    assert mod.snap_zone(0, 300, 1000, 600) == "يسار"


def test_right_zone(mod):
    assert mod.snap_zone(1000, 300, 1000, 600) == "يمين"


def test_top_zone(mod):
    assert mod.snap_zone(500, 0, 1000, 600) == "أعلى"


def test_bottom_zone(mod):
    assert mod.snap_zone(500, 600, 1000, 600) == "أسفل"


def test_middle(mod):
    assert mod.snap_zone(500, 300, 1000, 600) == "وسط"


def test_corner_top_wins(mod):
    assert mod.snap_zone(0, 0, 1000, 600) == "أعلى"


def test_bottom_left_corner(mod):
    assert mod.snap_zone(0, 600, 1000, 600) == "أسفل"


def test_just_outside_edge_is_middle(mod):
    assert mod.snap_zone(21, 300, 1000, 600) == "وسط"


def test_inside_edge_y(mod):
    assert mod.snap_zone(500, 20, 1000, 600) == "أعلى"


def test_reject_negative_x(mod):
    with pytest.raises(mod.SnapZoneError):
        mod.snap_zone(-1, 300, 1000, 600)


def test_reject_x_over_width(mod):
    with pytest.raises(mod.SnapZoneError):
        mod.snap_zone(1001, 300, 1000, 600)


def test_reject_negative_width(mod):
    with pytest.raises(mod.SnapZoneError):
        mod.snap_zone(5, 5, -10, 600)


def test_reject_bool(mod):
    with pytest.raises(mod.SnapZoneError):
        mod.snap_zone(True, 300, 1000, 600)


def test_reject_non_int(mod):
    with pytest.raises(mod.SnapZoneError):
        mod.snap_zone("0", 300, 1000, 600)


def test_error_is_value_error(mod):
    assert issubclass(mod.SnapZoneError, ValueError)
