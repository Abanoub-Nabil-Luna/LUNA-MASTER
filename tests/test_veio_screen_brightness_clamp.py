# -*- coding: utf-8 -*-
"""اختبارات تقييد سطوع الشاشة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_screen_brightness_clamp.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_screen_brightness_clamp", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_valid_unchanged(mod):
    assert mod.clamp_brightness(70) == {"value": 70, "changed": False}


def test_below_zero_raises(mod):
    assert mod.clamp_brightness(-5) == {"value": 0, "changed": True}


def test_above_hundred_lowers(mod):
    assert mod.clamp_brightness(150) == {"value": 100, "changed": True}


def test_zero_exact_unchanged(mod):
    assert mod.clamp_brightness(0) == {"value": 0, "changed": False}


def test_hundred_exact_unchanged(mod):
    assert mod.clamp_brightness(100) == {"value": 100, "changed": False}


def test_result_keys_fixed(mod):
    result = mod.clamp_brightness(50)
    assert set(result.keys()) == {"value", "changed"}


def test_value_always_in_bounds(mod):
    for v in (-100, -1, 0, 50, 99, 100, 999):
        assert 0 <= mod.clamp_brightness(v)["value"] <= 100


def test_changed_matches_movement(mod):
    for v in (-1, 101):
        assert mod.clamp_brightness(v)["changed"] is True
    for v in (0, 50, 100):
        assert mod.clamp_brightness(v)["changed"] is False


def test_reject_bool(mod):
    with pytest.raises(mod.BrightnessClampError):
        mod.clamp_brightness(True)


def test_reject_float(mod):
    with pytest.raises(mod.BrightnessClampError):
        mod.clamp_brightness(50.5)


def test_reject_str(mod):
    with pytest.raises(mod.BrightnessClampError):
        mod.clamp_brightness("50")


def test_reject_none(mod):
    with pytest.raises(mod.BrightnessClampError):
        mod.clamp_brightness(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.BrightnessClampError, ValueError)
