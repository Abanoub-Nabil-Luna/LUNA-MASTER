# -*- coding: utf-8 -*-
"""اختبارات أعمدة الإشارة (veio_signal_strength_bars) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_signal_strength_bars.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_signal_strength_bars", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bar_count(mod):
    assert mod.BAR_COUNT == 4


def test_zero_bars(mod):
    assert mod.signal_bars(0) == 0


def test_boundary_10_11(mod):
    assert mod.signal_bars(10) == 0
    assert mod.signal_bars(11) == 1


def test_boundary_35_36(mod):
    assert mod.signal_bars(35) == 1
    assert mod.signal_bars(36) == 2


def test_boundary_60_61(mod):
    assert mod.signal_bars(60) == 2
    assert mod.signal_bars(61) == 3


def test_boundary_85_86(mod):
    assert mod.signal_bars(85) == 3
    assert mod.signal_bars(86) == 4


def test_full_signal(mod):
    assert mod.signal_bars(100) == 4


def test_result_range(mod):
    for percent in (0, 5, 11, 36, 61, 86, 100):
        assert 0 <= mod.signal_bars(percent) <= 4


def test_reject_negative(mod):
    with pytest.raises(mod.SignalBarsError):
        mod.signal_bars(-1)


def test_reject_over_hundred(mod):
    with pytest.raises(mod.SignalBarsError):
        mod.signal_bars(101)


def test_message_mentions_range(mod):
    with pytest.raises(mod.SignalBarsError) as excinfo:
        mod.signal_bars(150)
    assert "100" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.SignalBarsError):
        mod.signal_bars(True)


def test_reject_float(mod):
    with pytest.raises(mod.SignalBarsError):
        mod.signal_bars(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.SignalBarsError, ValueError)
