# -*- coding: utf-8 -*-
"""اختبارات دلو وقت البطارية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_battery_time_bucket.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_battery_time_bucket", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_labels(mod):
    assert mod.BATTERY_TIME_LABELS == ("قريب من النفاد", "أقل من ساعة", "ساعة أو أكثر")


def test_zero_dying(mod):
    assert mod.battery_time_bucket(0) == "قريب من النفاد"


def test_nine_dying(mod):
    assert mod.battery_time_bucket(9) == "قريب من النفاد"


def test_ten_under_hour(mod):
    assert mod.battery_time_bucket(10) == "أقل من ساعة"


def test_fifty_nine_under_hour(mod):
    assert mod.battery_time_bucket(59) == "أقل من ساعة"


def test_sixty_hour_plus(mod):
    assert mod.battery_time_bucket(60) == "ساعة أو أكثر"


def test_large_hour_plus(mod):
    assert mod.battery_time_bucket(600) == "ساعة أو أكثر"


def test_result_from_labels_only(mod):
    for m in (0, 5, 15, 45, 120):
        assert mod.battery_time_bucket(m) in mod.BATTERY_TIME_LABELS


def test_reject_negative(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_bucket(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_bucket(True)


def test_reject_float(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_bucket(30.5)


def test_reject_str(mod):
    with pytest.raises(mod.BatteryTimeError):
        mod.battery_time_bucket("30")


def test_error_is_value_error(mod):
    assert issubclass(mod.BatteryTimeError, ValueError)
