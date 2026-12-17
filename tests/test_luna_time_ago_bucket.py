# -*- coding: utf-8 -*-
"""اختبارات دلو «منذ متى» — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_time_ago_bucket.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_time_ago_bucket", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_buckets(mod):
    assert mod.TIME_AGO_BUCKETS == ("الآن", "دقائق مضت", "ساعات مضت", "أيام مضت")


def test_zero_now(mod):
    assert mod.time_ago_bucket(0) == "الآن"


def test_fifty_nine_now(mod):
    assert mod.time_ago_bucket(59) == "الآن"


def test_sixty_minutes(mod):
    assert mod.time_ago_bucket(60) == "دقائق مضت"


def test_three_fives_nine_minutes(mod):
    assert mod.time_ago_bucket(3599) == "دقائق مضت"


def test_three_six_hundred_hours(mod):
    assert mod.time_ago_bucket(3600) == "ساعات مضت"


def test_eight_six_three_nine_nine_hours(mod):
    assert mod.time_ago_bucket(86399) == "ساعات مضت"


def test_eight_six_four_hundred_days(mod):
    assert mod.time_ago_bucket(86400) == "أيام مضت"


def test_result_from_buckets_only(mod):
    for s in (0, 30, 300, 5000, 100000):
        assert mod.time_ago_bucket(s) in mod.TIME_AGO_BUCKETS


def test_reject_negative(mod):
    with pytest.raises(mod.TimeAgoError):
        mod.time_ago_bucket(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.TimeAgoError):
        mod.time_ago_bucket(True)


def test_reject_float(mod):
    with pytest.raises(mod.TimeAgoError):
        mod.time_ago_bucket(90.5)


def test_reject_str(mod):
    with pytest.raises(mod.TimeAgoError):
        mod.time_ago_bucket("60")


def test_error_is_value_error(mod):
    assert issubclass(mod.TimeAgoError, ValueError)
