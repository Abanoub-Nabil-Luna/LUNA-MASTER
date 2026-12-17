# -*- coding: utf-8 -*-
"""اختبارات مشبك الشفافية (veio_window_opacity_clamp) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_window_opacity_clamp.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_window_opacity_clamp", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_min_alpha_value(mod):
    assert mod.MIN_ALPHA == 38


def test_full_opacity(mod):
    assert mod.opacity_alpha(100) == 255


def test_half_opacity(mod):
    assert mod.opacity_alpha(50) == 128


def test_zero_stays_zero(mod):
    assert mod.opacity_alpha(0) == 0


def test_tiny_clamped_to_min(mod):
    assert mod.opacity_alpha(5) == 38


def test_one_clamped_to_min(mod):
    assert mod.opacity_alpha(1) == 38


def test_at_min_boundary(mod):
    result = mod.opacity_alpha(15)
    assert result == 38


def test_above_min_not_clamped(mod):
    result = mod.opacity_alpha(20)
    assert result == 51


def test_rounding_applied(mod):
    assert mod.opacity_alpha(33) == round(33 * 255 / 100)


def test_result_always_in_range(mod):
    for percent in (0, 5, 15, 40, 70, 100):
        assert 0 <= mod.opacity_alpha(percent) <= 255


def test_reject_negative(mod):
    with pytest.raises(mod.OpacityClampError):
        mod.opacity_alpha(-1)


def test_reject_over_hundred(mod):
    with pytest.raises(mod.OpacityClampError):
        mod.opacity_alpha(101)


def test_message_mentions_range(mod):
    with pytest.raises(mod.OpacityClampError) as excinfo:
        mod.opacity_alpha(150)
    assert "100" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.OpacityClampError):
        mod.opacity_alpha(True)


def test_reject_float(mod):
    with pytest.raises(mod.OpacityClampError):
        mod.opacity_alpha(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.OpacityClampError, ValueError)
