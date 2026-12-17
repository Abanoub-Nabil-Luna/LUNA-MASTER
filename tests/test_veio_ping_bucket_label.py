# -*- coding: utf-8 -*-
"""اختبارات وسم زمن الاستجابة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_ping_bucket_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_ping_bucket_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_labels(mod):
    assert mod.PING_LABELS == ("ممتاز", "جيد", "مقبول", "مرتفع")


def test_zero_excellent(mod):
    assert mod.ping_bucket_label(0) == "ممتاز"


def test_twenty_nine_excellent(mod):
    assert mod.ping_bucket_label(29) == "ممتاز"


def test_thirty_good(mod):
    assert mod.ping_bucket_label(30) == "جيد"


def test_seventy_nine_good(mod):
    assert mod.ping_bucket_label(79) == "جيد"


def test_eighty_acceptable(mod):
    assert mod.ping_bucket_label(80) == "مقبول"


def test_one_forty_nine_acceptable(mod):
    assert mod.ping_bucket_label(149) == "مقبول"


def test_one_fifty_high(mod):
    assert mod.ping_bucket_label(150) == "مرتفع"


def test_result_from_labels_only(mod):
    for ms in (0, 15, 45, 100, 200, 900):
        assert mod.ping_bucket_label(ms) in mod.PING_LABELS


def test_reject_negative(mod):
    with pytest.raises(mod.PingBucketError):
        mod.ping_bucket_label(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.PingBucketError):
        mod.ping_bucket_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.PingBucketError):
        mod.ping_bucket_label(45.5)


def test_reject_str(mod):
    with pytest.raises(mod.PingBucketError):
        mod.ping_bucket_label("50")


def test_error_is_value_error(mod):
    assert issubclass(mod.PingBucketError, ValueError)
