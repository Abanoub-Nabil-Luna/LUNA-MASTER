# -*- coding: utf-8 -*-
"""اختبارات وصف وقت البطارية (veio_battery_minutes_left_label) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_battery_minutes_left_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_battery_minutes_left_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_under_hour(mod):
    assert mod.battery_time_label(45) == "أقل من ساعة"


def test_boundary_59_60(mod):
    assert mod.battery_time_label(59) == "أقل من ساعة"
    assert mod.battery_time_label(60) == "أقل من ساعتين"


def test_under_two_hours(mod):
    assert mod.battery_time_label(90) == "أقل من ساعتين"


def test_boundary_119_120(mod):
    assert mod.battery_time_label(119) == "أقل من ساعتين"
    assert mod.battery_time_label(120) == "بضع ساعات"


def test_few_hours(mod):
    assert mod.battery_time_label(180) == "بضع ساعات"


def test_boundary_299_300(mod):
    assert mod.battery_time_label(299) == "بضع ساعات"
    assert mod.battery_time_label(300) == "نصف يوم تقريبًا"


def test_half_day(mod):
    assert mod.battery_time_label(480) == "نصف يوم تقريبًا"


def test_boundary_599_600(mod):
    assert mod.battery_time_label(599) == "نصف يوم تقريبًا"
    assert mod.battery_time_label(600) == "يوم كامل تقريبًا"


def test_full_day(mod):
    assert mod.battery_time_label(1440) == "يوم كامل تقريبًا"


def test_zero_under_hour(mod):
    assert mod.battery_time_label(0) == "أقل من ساعة"


def test_reject_negative(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_label(-1)


def test_message_mentions_non_negative(mod):
    with pytest.raises(mod.BatteryTimeError) as excinfo:
        mod.battery_time_label(-30)
    assert "سالب" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_label(45.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BatteryTimeError, ValueError)
