# -*- coding: utf-8 -*-
"""اختبارات سلال البطارية (veio_battery_percent_bucket) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_battery_percent_bucket.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_battery_percent_bucket", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_buckets_names(mod):
    assert mod.BUCKETS == ("حرج", "منخفض", "متوسط", "جيد")


def test_zero_critical(mod):
    assert mod.battery_bucket(0) == "حرج"


def test_boundary_15_16(mod):
    assert mod.battery_bucket(15) == "حرج"
    assert mod.battery_bucket(16) == "منخفض"


def test_boundary_40_41(mod):
    assert mod.battery_bucket(40) == "منخفض"
    assert mod.battery_bucket(41) == "متوسط"


def test_boundary_70_71(mod):
    assert mod.battery_bucket(70) == "متوسط"
    assert mod.battery_bucket(71) == "جيد"


def test_hundred_good(mod):
    assert mod.battery_bucket(100) == "جيد"


def test_result_from_buckets_only(mod):
    for percent in (0, 15, 16, 40, 41, 70, 71, 100):
        assert mod.battery_bucket(percent) in mod.BUCKETS


def test_reject_negative(mod):
    with pytest.raises(mod.BatteryBucketError):
        mod.battery_bucket(-1)


def test_reject_over_hundred(mod):
    with pytest.raises(mod.BatteryBucketError):
        mod.battery_bucket(101)


def test_reject_bool(mod):
    with pytest.raises(mod.BatteryBucketError):
        mod.battery_bucket(True)


def test_reject_float(mod):
    with pytest.raises(mod.BatteryBucketError):
        mod.battery_bucket(50.5)


def test_reject_non_int(mod):
    with pytest.raises(mod.BatteryBucketError):
        mod.battery_bucket("50")


def test_message_mentions_range(mod):
    with pytest.raises(mod.BatteryBucketError) as excinfo:
        mod.battery_bucket(150)
    assert "0" in str(excinfo.value) and "100" in str(excinfo.value)


def test_error_is_value_error(mod):
    assert issubclass(mod.BatteryBucketError, ValueError)
