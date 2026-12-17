# -*- coding: utf-8 -*-
"""اختبارات وسم طور القمر — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_moon_phase_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_moon_phase_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_eight_phases(mod):
    assert mod.MOON_PHASES_COUNT == 8
    assert len(mod.MOON_PHASES) == 8


def test_zero_new_moon(mod):
    assert mod.moon_phase_label(0) == "محاق"


def test_four_full_moon(mod):
    assert mod.moon_phase_label(4) == "بدر"


def test_seven_waning_crescent(mod):
    assert mod.moon_phase_label(7) == "هلال متناقص"


def test_all_round_trip(mod):
    for p in range(8):
        assert mod.moon_phase_label(p) == mod.MOON_PHASES[p]


def test_names_unique(mod):
    assert len(set(mod.MOON_PHASES)) == 8


def test_names_non_empty(mod):
    for name in mod.MOON_PHASES:
        assert isinstance(name, str) and name != ""


def test_reject_negative(mod):
    with pytest.raises(mod.MoonPhaseError):
        mod.moon_phase_label(-1)


def test_reject_eight(mod):
    with pytest.raises(mod.MoonPhaseError):
        mod.moon_phase_label(8)


def test_reject_bool(mod):
    with pytest.raises(mod.MoonPhaseError):
        mod.moon_phase_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.MoonPhaseError):
        mod.moon_phase_label(3.0)


def test_reject_str(mod):
    with pytest.raises(mod.MoonPhaseError):
        mod.moon_phase_label("4")


def test_error_is_value_error(mod):
    assert issubclass(mod.MoonPhaseError, ValueError)
