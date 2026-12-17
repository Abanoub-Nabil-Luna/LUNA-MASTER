# -*- coding: utf-8 -*-
"""اختبارات veio_thermal_throttle_tier — عقد الخنق الحراري محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_thermal_throttle_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_thermal_throttle_tier", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_tier_normal(mod):
    assert mod.thermal_tier(0) == "طبيعي"
    assert mod.thermal_tier(45) == "طبيعي"
    assert mod.thermal_tier(60) == "طبيعي"


def test_tier_warm(mod):
    assert mod.thermal_tier(61) == "دافئ"
    assert mod.thermal_tier(75) == "دافئ"
    assert mod.thermal_tier(75.0) == "دافئ"


def test_tier_partial(mod):
    assert mod.thermal_tier(76) == "خانق جزئيًا"
    assert mod.thermal_tier(85) == "خانق جزئيًا"


def test_tier_heavy(mod):
    assert mod.thermal_tier(86) == "خانق بقوة"
    assert mod.thermal_tier(95) == "خانق بقوة"


def test_tier_danger(mod):
    assert mod.thermal_tier(96) == "خطر إيقاف"
    assert mod.thermal_tier(120) == "خطر إيقاف"


def test_temp_out_of_range(mod):
    with pytest.raises(mod.ThermalThrottleError) as ei:
        mod.thermal_tier(-1)
    assert "المدى" in str(ei.value)
    with pytest.raises(mod.ThermalThrottleError):
        mod.thermal_tier(121)


def test_temp_bool_rejected(mod):
    with pytest.raises(mod.ThermalThrottleError):
        mod.thermal_tier(True)


def test_temp_non_numeric(mod):
    for bad in ("80", None, [80]):
        with pytest.raises(mod.ThermalThrottleError):
            mod.thermal_tier(bad)


def test_temp_nan_inf(mod):
    for bad in (float("nan"), float("inf")):
        with pytest.raises(mod.ThermalThrottleError):
            mod.thermal_tier(bad)


def test_clock_no_throttle(mod):
    assert mod.throttle_clock_limit(50, 3000) == 3000
    assert mod.throttle_clock_limit(75, 3000) == 3000


def test_clock_partial(mod):
    assert mod.throttle_clock_limit(80, 3000) == 2100
    assert mod.throttle_clock_limit(85, 2500) == 1750


def test_clock_heavy(mod):
    assert mod.throttle_clock_limit(90, 3000) == 1500


def test_clock_danger(mod):
    assert mod.throttle_clock_limit(100, 3000) == 0


def test_clock_base_out_of_range(mod):
    with pytest.raises(mod.ThermalThrottleError):
        mod.throttle_clock_limit(50, 99)
    with pytest.raises(mod.ThermalThrottleError):
        mod.throttle_clock_limit(50, 10001)


def test_clock_base_non_int(mod):
    with pytest.raises(mod.ThermalThrottleError):
        mod.throttle_clock_limit(50, 3000.5)
    with pytest.raises(mod.ThermalThrottleError):
        mod.throttle_clock_limit(50, True)
