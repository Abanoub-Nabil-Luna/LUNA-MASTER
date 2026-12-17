# -*- coding: utf-8 -*-
"""اختبارات وسم اتجاه درجة الحرارة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_temperature_trend_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_temperature_trend_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_labels(mod):
    assert mod.TREND_LABELS == ("ارتفاع", "انخفاض", "ثابت")


def test_positive_rise(mod):
    assert mod.temperature_trend_label(3) == "ارتفاع"


def test_one_rise(mod):
    assert mod.temperature_trend_label(1) == "ارتفاع"


def test_negative_drop(mod):
    assert mod.temperature_trend_label(-2) == "انخفاض"


def test_minus_one_drop(mod):
    assert mod.temperature_trend_label(-1) == "انخفاض"


def test_zero_steady(mod):
    assert mod.temperature_trend_label(0) == "ثابت"


def test_large_positive(mod):
    assert mod.temperature_trend_label(40) == "ارتفاع"


def test_result_from_labels_only(mod):
    for d in (-10, -1, 0, 1, 10):
        assert mod.temperature_trend_label(d) in mod.TREND_LABELS


def test_rise_and_drop_opposite(mod):
    assert mod.temperature_trend_label(5) != mod.temperature_trend_label(-5)


def test_reject_bool(mod):
    with pytest.raises(mod.TrendLabelError):
        mod.temperature_trend_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.TrendLabelError):
        mod.temperature_trend_label(1.5)


def test_reject_str(mod):
    with pytest.raises(mod.TrendLabelError):
        mod.temperature_trend_label("+2")


def test_reject_none(mod):
    with pytest.raises(mod.TrendLabelError):
        mod.temperature_trend_label(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.TrendLabelError, ValueError)
