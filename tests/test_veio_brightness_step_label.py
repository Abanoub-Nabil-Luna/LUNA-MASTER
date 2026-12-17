# -*- coding: utf-8 -*-
"""اختبارات وسم درجة السطوع — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_brightness_step_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_brightness_step_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_five_steps(mod):
    assert mod.BRIGHTNESS_STEPS == ("مطفأ", "خافت", "معتدل", "ساطع", "أقصى")


def test_zero_off(mod):
    assert mod.brightness_step_label(0) == "مطفأ"


def test_one_dim(mod):
    assert mod.brightness_step_label(1) == "خافت"


def test_twenty_five_dim(mod):
    assert mod.brightness_step_label(25) == "خافت"


def test_twenty_six_medium(mod):
    assert mod.brightness_step_label(26) == "معتدل"


def test_fifty_medium(mod):
    assert mod.brightness_step_label(50) == "معتدل"


def test_fifty_one_bright(mod):
    assert mod.brightness_step_label(51) == "ساطع"


def test_seventy_five_bright(mod):
    assert mod.brightness_step_label(75) == "ساطع"


def test_seventy_six_max(mod):
    assert mod.brightness_step_label(76) == "أقصى"


def test_hundred_max(mod):
    assert mod.brightness_step_label(100) == "أقصى"


def test_result_from_steps_only(mod):
    for v in range(101):
        assert mod.brightness_step_label(v) in mod.BRIGHTNESS_STEPS


def test_reject_negative(mod):
    with pytest.raises(mod.BrightnessStepError):
        mod.brightness_step_label(-1)


def test_reject_above_hundred(mod):
    with pytest.raises(mod.BrightnessStepError):
        mod.brightness_step_label(101)


def test_reject_bool(mod):
    with pytest.raises(mod.BrightnessStepError):
        mod.brightness_step_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.BrightnessStepError):
        mod.brightness_step_label(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BrightnessStepError, ValueError)
