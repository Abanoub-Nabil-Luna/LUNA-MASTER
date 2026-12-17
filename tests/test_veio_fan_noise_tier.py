# -*- coding: utf-8 -*-
"""اختبارات فئة ضجيج المراوح — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_fan_noise_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_fan_noise_tier", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_tiers(mod):
    assert mod.FAN_NOISE_TIERS == ("صامت", "هادئ", "ملحوظ", "مرتفع")


def test_zero_silent(mod):
    assert mod.fan_noise_tier(0) == "صامت"


def test_twenty_four_silent(mod):
    assert mod.fan_noise_tier(24) == "صامت"


def test_twenty_five_quiet(mod):
    assert mod.fan_noise_tier(25) == "هادئ"


def test_forty_nine_quiet(mod):
    assert mod.fan_noise_tier(49) == "هادئ"


def test_fifty_noticeable(mod):
    assert mod.fan_noise_tier(50) == "ملحوظ"


def test_seventy_four_noticeable(mod):
    assert mod.fan_noise_tier(74) == "ملحوظ"


def test_seventy_five_loud(mod):
    assert mod.fan_noise_tier(75) == "مرتفع"


def test_hundred_loud(mod):
    assert mod.fan_noise_tier(100) == "مرتفع"


def test_result_from_tiers_only(mod):
    for v in range(101):
        assert mod.fan_noise_tier(v) in mod.FAN_NOISE_TIERS


def test_reject_negative(mod):
    with pytest.raises(mod.FanNoiseError):
        mod.fan_noise_tier(-1)


def test_reject_above_hundred(mod):
    with pytest.raises(mod.FanNoiseError):
        mod.fan_noise_tier(101)


def test_reject_bool(mod):
    with pytest.raises(mod.FanNoiseError):
        mod.fan_noise_tier(True)


def test_reject_float(mod):
    with pytest.raises(mod.FanNoiseError):
        mod.fan_noise_tier(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.FanNoiseError, ValueError)
