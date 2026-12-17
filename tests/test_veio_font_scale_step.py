# -*- coding: utf-8 -*-
"""اختبارات درجة مقياس الخط — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_font_scale_step.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_font_scale_step", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_five_steps(mod):
    assert mod.FONT_STEPS == (0.75, 0.85, 1.0, 1.15, 1.3)


def test_exact_step_unchanged(mod):
    assert mod.nearest_font_step(1.0) == 1.0


def test_point_eight_to_point_seventy_five(mod):
    assert mod.nearest_font_step(0.8) == 0.75


def test_one_point_zero_eight(mod):
    assert mod.nearest_font_step(1.08) == 1.0


def test_upper_bound_maps_to_top(mod):
    assert mod.nearest_font_step(2.0) == 1.3


def test_lower_bound_maps_to_bottom(mod):
    assert mod.nearest_font_step(0.5) == 0.75


def test_int_scale_accepted(mod):
    assert mod.nearest_font_step(1) == 1.0


def test_result_from_steps_only(mod):
    for s in (0.5, 0.7, 0.9, 1.1, 1.25, 1.5, 2.0):
        assert mod.nearest_font_step(s) in mod.FONT_STEPS


def test_reject_below_range(mod):
    with pytest.raises(mod.FontScaleError):
        mod.nearest_font_step(0.4)


def test_reject_above_range(mod):
    with pytest.raises(mod.FontScaleError):
        mod.nearest_font_step(2.1)


def test_reject_bool(mod):
    with pytest.raises(mod.FontScaleError):
        mod.nearest_font_step(True)


def test_reject_non_number(mod):
    with pytest.raises(mod.FontScaleError):
        mod.nearest_font_step("1.0")


def test_error_is_value_error(mod):
    assert issubclass(mod.FontScaleError, ValueError)
