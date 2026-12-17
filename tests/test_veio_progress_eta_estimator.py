# -*- coding: utf-8 -*-
"""اختبارات مُقدّر الوقت المتبقي (veio_progress_eta_estimator) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_progress_eta_estimator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_progress_eta_estimator", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_half_at_rate_ten(mod):
    result = mod.estimate_eta(50, 10)
    assert result["seconds"] == 5
    assert result["remaining_percent"] == 50


def test_zero_percent(mod):
    assert mod.estimate_eta(0, 4)["seconds"] == 25


def test_hundred_percent(mod):
    assert mod.estimate_eta(100, 3)["seconds"] == 0


def test_ceiling_rounding(mod):
    result = mod.estimate_eta(99, 2)
    assert result["seconds"] == 1


def test_fractional_rate(mod):
    result = mod.estimate_eta(50, 3)
    assert result["seconds"] == 17


def test_keys(mod):
    result = mod.estimate_eta(10, 5)
    assert set(result.keys()) == {"remaining_percent", "rate", "seconds"}


def test_label_zero(mod):
    assert mod.eta_label(0) == "انتهى"


def test_label_seconds(mod):
    assert mod.eta_label(45) == "45 ثانية"


def test_label_one_minute(mod):
    assert mod.eta_label(60) == "دقيقة"


def test_label_two_minutes(mod):
    assert mod.eta_label(120) == "دقيقتان"


def test_label_three_to_ten(mod):
    assert mod.eta_label(180) == "3 دقائق"
    assert mod.eta_label(600) == "10 دقائق"


def test_label_eleven_plus(mod):
    assert mod.eta_label(660) == "11 دقيقة"


def test_reject_percent_over_hundred(mod):
    with pytest.raises(mod.EtaError):
        mod.estimate_eta(101, 5)


def test_reject_negative_percent(mod):
    with pytest.raises(mod.EtaError):
        mod.estimate_eta(-1, 5)


def test_reject_zero_rate(mod):
    with pytest.raises(mod.EtaError):
        mod.estimate_eta(50, 0)


def test_reject_negative_rate(mod):
    with pytest.raises(mod.EtaError):
        mod.estimate_eta(50, -2)


def test_reject_bool_inputs(mod):
    with pytest.raises(mod.EtaError):
        mod.estimate_eta(True, 5)


def test_reject_non_number(mod):
    with pytest.raises(mod.EtaError):
        mod.estimate_eta("50", 5)


def test_reject_negative_label_seconds(mod):
    with pytest.raises(mod.EtaError):
        mod.eta_label(-5)


def test_error_is_value_error(mod):
    assert issubclass(mod.EtaError, ValueError)
