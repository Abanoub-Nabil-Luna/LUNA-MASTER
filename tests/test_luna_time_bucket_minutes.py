# -*- coding: utf-8 -*-
"""اختبارات دلو المدة الزمنية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_time_bucket_minutes.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_time_bucket_minutes", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_buckets(mod):
    assert mod.TIME_BUCKETS == ("لحظات", "ربع ساعة", "أقل من ساعة", "ساعة أو أكثر")


def test_zero_moments(mod):
    assert mod.time_bucket(0) == "لحظات"


def test_four_moments(mod):
    assert mod.time_bucket(4) == "لحظات"


def test_five_quarter(mod):
    assert mod.time_bucket(5) == "ربع ساعة"


def test_fourteen_quarter(mod):
    assert mod.time_bucket(14) == "ربع ساعة"


def test_fifteen_under_hour(mod):
    assert mod.time_bucket(15) == "أقل من ساعة"


def test_fifty_nine_under_hour(mod):
    assert mod.time_bucket(59) == "أقل من ساعة"


def test_sixty_hour_plus(mod):
    assert mod.time_bucket(60) == "ساعة أو أكثر"


def test_large_hour_plus(mod):
    assert mod.time_bucket(600) == "ساعة أو أكثر"


def test_result_from_buckets_only(mod):
    for m in (0, 3, 7, 20, 45, 120):
        assert mod.time_bucket(m) in mod.TIME_BUCKETS


def test_reject_negative(mod):
    with pytest.raises(mod.TimeBucketError):
        mod.time_bucket(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.TimeBucketError):
        mod.time_bucket(True)


def test_reject_float(mod):
    with pytest.raises(mod.TimeBucketError):
        mod.time_bucket(10.5)


def test_reject_str(mod):
    with pytest.raises(mod.TimeBucketError):
        mod.time_bucket("10")


def test_error_is_value_error(mod):
    assert issubclass(mod.TimeBucketError, ValueError)
