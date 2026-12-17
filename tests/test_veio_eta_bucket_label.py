# -*- coding: utf-8 -*-
"""اختبارات وسم زمن الانتهاء — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_eta_bucket_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_eta_bucket_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_labels(mod):
    assert mod.ETA_LABELS == ("أقل من دقيقة", "أقل من ساعة", "ساعة أو أكثر")


def test_zero_under_minute(mod):
    assert mod.eta_bucket_label(0) == "أقل من دقيقة"


def test_fifty_nine_under_minute(mod):
    assert mod.eta_bucket_label(59) == "أقل من دقيقة"


def test_sixty_under_hour(mod):
    assert mod.eta_bucket_label(60) == "أقل من ساعة"


def test_three_fives_nine_under_hour(mod):
    assert mod.eta_bucket_label(3599) == "أقل من ساعة"


def test_three_thousand_six_hundred_hour_plus(mod):
    assert mod.eta_bucket_label(3600) == "ساعة أو أكثر"


def test_large_hour_plus(mod):
    assert mod.eta_bucket_label(86400) == "ساعة أو أكثر"


def test_result_from_labels_only(mod):
    for s in (0, 30, 90, 1200, 4000):
        assert mod.eta_bucket_label(s) in mod.ETA_LABELS


def test_reject_negative(mod):
    with pytest.raises(mod.EtaBucketError):
        mod.eta_bucket_label(-1)


def test_reject_bool(mod):
    with pytest.raises(mod.EtaBucketError):
        mod.eta_bucket_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.EtaBucketError):
        mod.eta_bucket_label(90.5)


def test_reject_str(mod):
    with pytest.raises(mod.EtaBucketError):
        mod.eta_bucket_label("60")


def test_error_is_value_error(mod):
    assert issubclass(mod.EtaBucketError, ValueError)
