# -*- coding: utf-8 -*-
"""اختبارات طور شحن البطارية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_battery_charge_phase.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_battery_charge_phase", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_phases(mod):
    assert mod.BATTERY_PHASES == ("منخفض", "متوسط", "مرتفع", "مكتمل")


def test_zero_low(mod):
    assert mod.battery_charge_phase(0) == "منخفض"


def test_fifteen_low(mod):
    assert mod.battery_charge_phase(15) == "منخفض"


def test_sixteen_medium(mod):
    assert mod.battery_charge_phase(16) == "متوسط"


def test_fifty_medium(mod):
    assert mod.battery_charge_phase(50) == "متوسط"


def test_eighty_high(mod):
    assert mod.battery_charge_phase(80) == "مرتفع"


def test_ninety_nine_high(mod):
    assert mod.battery_charge_phase(99) == "مرتفع"


def test_hundred_full(mod):
    assert mod.battery_charge_phase(100) == "مكتمل"


def test_result_from_phases_only(mod):
    for p in range(101):
        assert mod.battery_charge_phase(p) in mod.BATTERY_PHASES


def test_reject_negative(mod):
    with pytest.raises(mod.BatteryPhaseError):
        mod.battery_charge_phase(-1)


def test_reject_above_hundred(mod):
    with pytest.raises(mod.BatteryPhaseError):
        mod.battery_charge_phase(101)


def test_reject_bool(mod):
    with pytest.raises(mod.BatteryPhaseError):
        mod.battery_charge_phase(True)


def test_reject_float(mod):
    with pytest.raises(mod.BatteryPhaseError):
        mod.battery_charge_phase(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BatteryPhaseError, ValueError)
