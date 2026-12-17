# -*- coding: utf-8 -*-
"""اختبارات تجميع المدد (luna_duration_bucket_ar) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_duration_bucket_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_duration_bucket_ar", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_buckets_names(mod):
    assert mod.BUCKETS == ("ثوانٍ", "دقائق", "ساعات", "أيام")


def test_zero_is_seconds(mod):
    assert mod.bucket_for(0) == "ثوانٍ"


def test_fifty_nine_seconds(mod):
    assert mod.bucket_for(59) == "ثوانٍ"


def test_sixty_is_minutes(mod):
    assert mod.bucket_for(60) == "دقائق"


def test_boundary_3599_3600(mod):
    assert mod.bucket_for(3599) == "دقائق"
    assert mod.bucket_for(3600) == "ساعات"


def test_boundary_86399_86400(mod):
    assert mod.bucket_for(86399) == "ساعات"
    assert mod.bucket_for(86400) == "أيام"


def test_describe_ninety(mod):
    result = mod.describe_duration(90)
    assert result["bucket"] == "دقائق"
    assert result["value"] == 1


def test_describe_zero(mod):
    result = mod.describe_duration(0)
    assert result["bucket"] == "ثوانٍ"
    assert result["value"] == 0


def test_describe_two_hours(mod):
    result = mod.describe_duration(7200)
    assert result["bucket"] == "ساعات"
    assert result["value"] == 2


def test_describe_three_days(mod):
    result = mod.describe_duration(259200)
    assert result["bucket"] == "أيام"
    assert result["value"] == 3


def test_describe_floor_not_round(mod):
    result = mod.describe_duration(119)
    assert result["value"] == 1


def test_describe_keys(mod):
    result = mod.describe_duration(30)
    assert set(result.keys()) == {"bucket", "value"}


def test_reject_negative(mod):
    with pytest.raises(mod.DurationBucketError):
        mod.bucket_for(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.DurationBucketError):
        mod.bucket_for(True)


def test_reject_non_int(mod):
    with pytest.raises(mod.DurationBucketError):
        mod.bucket_for("60")


def test_reject_float(mod):
    with pytest.raises(mod.DurationBucketError):
        mod.describe_duration(90.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.DurationBucketError, ValueError)
