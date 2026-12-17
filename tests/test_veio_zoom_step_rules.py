# -*- coding: utf-8 -*-
"""اختبارات درجات التكبير (veio_zoom_step_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_zoom_step_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_zoom_step_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_nine_levels(mod):
    assert len(mod.ZOOM_LEVELS) == 9
    assert mod.ZOOM_LEVELS[0] == 0.25 and mod.ZOOM_LEVELS[-1] == 4.0


def test_step_in_once(mod):
    assert mod.step_in(1.0) == 1.25


def test_step_in_twice(mod):
    assert mod.step_in(1.0, 2) == 1.5


def test_step_in_clamped_at_max(mod):
    assert mod.step_in(4.0) == 4.0
    assert mod.step_in(3.0, 5) == 4.0


def test_step_out_once(mod):
    assert mod.step_out(1.0) == 0.75


def test_step_out_clamped_at_min(mod):
    assert mod.step_out(0.25) == 0.25
    assert mod.step_out(0.5, 9) == 0.25


def test_index_of(mod):
    assert mod.index_of(1.25) == 4
    assert mod.index_of(0.25) == 0
    assert mod.index_of(4.0) == 8


def test_clamp_low(mod):
    assert mod.clamp_zoom(0.1) == 0.25


def test_clamp_high(mod):
    assert mod.clamp_zoom(9) == 4.0


def test_clamp_middle_untouched(mod):
    assert mod.clamp_zoom(1.3) == 1.3


def test_reject_unlisted_level(mod):
    with pytest.raises(mod.ZoomError):
        mod.step_in(1.3)


def test_reject_zero_steps(mod):
    with pytest.raises(mod.ZoomError):
        mod.step_in(1.0, 0)


def test_reject_bool_factor(mod):
    with pytest.raises(mod.ZoomError):
        mod.step_in(True)


def test_reject_bool_steps(mod):
    with pytest.raises(mod.ZoomError):
        mod.step_in(1.0, True)


def test_reject_non_numeric(mod):
    with pytest.raises(mod.ZoomError):
        mod.clamp_zoom("1.0")


def test_error_is_value_error(mod):
    assert issubclass(mod.ZoomError, ValueError)
