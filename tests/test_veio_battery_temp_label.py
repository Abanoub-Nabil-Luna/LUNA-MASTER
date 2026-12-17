# -*- coding: utf-8 -*-
"""اختبارات وسم حرارة البطارية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_battery_temp_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_battery_temp_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_labels(mod):
    assert mod.BATTERY_TEMP_LABELS == ("متجمد", "طبيعي", "ساخن", "خطر")


def test_minus_five_frozen(mod):
    assert mod.battery_temp_label(-5) == "متجمد"


def test_minus_twenty_frozen(mod):
    assert mod.battery_temp_label(-20) == "متجمد"


def test_zero_normal(mod):
    assert mod.battery_temp_label(0) == "طبيعي"


def test_forty_five_normal(mod):
    assert mod.battery_temp_label(45) == "طبيعي"


def test_forty_six_hot(mod):
    assert mod.battery_temp_label(46) == "ساخن"


def test_sixty_hot(mod):
    assert mod.battery_temp_label(60) == "ساخن"


def test_sixty_one_danger(mod):
    assert mod.battery_temp_label(61) == "خطر"


def test_eighty_danger(mod):
    assert mod.battery_temp_label(80) == "خطر"


def test_result_from_labels_only(mod):
    for t in (-20, -10, 0, 25, 50, 70, 80):
        assert mod.battery_temp_label(t) in mod.BATTERY_TEMP_LABELS


def test_reject_below_minus_twenty(mod):
    with pytest.raises(mod.BatteryTempError):
        mod.battery_temp_label(-21)


def test_reject_above_eighty(mod):
    with pytest.raises(mod.BatteryTempError):
        mod.battery_temp_label(81)


def test_reject_bool(mod):
    with pytest.raises(mod.BatteryTempError):
        mod.battery_temp_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.BatteryTempError):
        mod.battery_temp_label(30.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BatteryTempError, ValueError)
