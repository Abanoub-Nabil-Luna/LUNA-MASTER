# -*- coding: utf-8 -*-
"""اختبارات درجات التكبير (veio_dpi_scale_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_dpi_scale_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_dpi_scale_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_exact_scales_pass_through(mod):
    for scale in mod.ALLOWED_SCALES:
        assert mod.nearest_scale(scale) == scale


def test_snap_down(mod):
    assert mod.nearest_scale(1.1) == 1.0
    assert mod.nearest_scale(1.3) == 1.25


def test_snap_up(mod):
    assert mod.nearest_scale(1.4) == 1.5
    assert mod.nearest_scale(2.9) == 3.0


def test_tie_prefers_lower(mod):
    assert mod.nearest_scale(1.875) == 1.75


def test_above_max_allowed_snaps_to_three(mod):
    assert mod.nearest_scale(4.9) == 3.0


def test_int_input_accepted(mod):
    assert mod.nearest_scale(2) == 2.0


def test_result_always_allowed(mod):
    for probe in (1.05, 1.6, 1.9, 2.2, 2.75):
        assert mod.nearest_scale(probe) in mod.ALLOWED_SCALES


def test_percent(mod):
    assert mod.scale_percent(1.2) == 125
    assert mod.scale_percent(2) == 200


def test_percent_matches_nearest(mod):
    assert mod.scale_percent(1.875) == 175


def test_reject_zero(mod):
    with pytest.raises(mod.ScaleError):
        mod.nearest_scale(0)


def test_reject_negative(mod):
    with pytest.raises(mod.ScaleError):
        mod.nearest_scale(-1.5)


def test_reject_above_input_cap(mod):
    with pytest.raises(mod.ScaleError):
        mod.nearest_scale(5.1)


def test_reject_bool(mod):
    with pytest.raises(mod.ScaleError):
        mod.nearest_scale(True)


def test_reject_non_numeric(mod):
    with pytest.raises(mod.ScaleError):
        mod.nearest_scale("1.5")


def test_error_is_value_error(mod):
    assert issubclass(mod.ScaleError, ValueError)
