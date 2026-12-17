# -*- coding: utf-8 -*-
"""اختبارات veio_brightness_curve_step — عقد منحنى السطوع محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_brightness_curve_step.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_brightness_curve_step", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_step_edges(mod):
    assert mod.brightness_step(0, 10) == 0
    assert mod.brightness_step(100, 10) == 10
    assert mod.brightness_step(100, 255) == 255


def test_step_mid_quadratic(mod):
    assert mod.brightness_step(50, 10) == 2


def test_step_quarter(mod):
    assert mod.brightness_step(25, 10) == 1


def test_step_high(mod):
    assert mod.brightness_step(80, 10) == 6


def test_position_edges(mod):
    assert mod.brightness_position(0, 10) == 0
    assert mod.brightness_position(10, 10) == 100
    assert mod.brightness_position(255, 255) == 100


def test_position_midpoints(mod):
    assert mod.brightness_position(5, 10) == 71
    assert mod.brightness_position(2, 10) == 45


def test_position_out_of_range_rejected(mod):
    with pytest.raises(mod.BrightnessCurveError):
        mod.brightness_position(11, 10)


def test_position_out_of_range_rejected_negative(mod):
    with pytest.raises(mod.BrightnessCurveError) as ei:
        mod.brightness_position(-1, 10)
    assert "مدى" in str(ei.value)


def test_position_bad_max_step(mod):
    for bad in (0, 256, True, "10"):
        with pytest.raises(mod.BrightnessCurveError):
            mod.brightness_position(5, bad)


def test_step_out_of_range_rejected(mod):
    with pytest.raises(mod.BrightnessCurveError):
        mod.brightness_step(101, 10)
    with pytest.raises(mod.BrightnessCurveError):
        mod.brightness_step(-1, 10)


def test_step_bool_rejected(mod):
    with pytest.raises(mod.BrightnessCurveError):
        mod.brightness_step(True, 10)


def test_step_non_int_rejected(mod):
    for bad in ("50", 50.0, None, [50]):
        with pytest.raises(mod.BrightnessCurveError):
            mod.brightness_step(bad, 10)
