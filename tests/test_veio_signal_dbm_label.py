# -*- coding: utf-8 -*-
"""اختبارات veio_signal_dbm_label — عقد تسمية الإشارة محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_signal_dbm_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_signal_dbm_label", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_tier_excellent(mod):
    assert mod.signal_bars(-30) == 4
    assert mod.signal_bars(-45) == 4
    assert mod.signal_bars(-55) == 4
    assert mod.signal_dbm_label(-45) == "4/4 ممتاز"


def test_tier_very_good(mod):
    assert mod.signal_bars(-56) == 3
    assert mod.signal_bars(-67) == 3
    assert mod.signal_dbm_label(-60) == "3/4 جيد جدًا"


def test_tier_good(mod):
    assert mod.signal_bars(-68) == 2
    assert mod.signal_bars(-75) == 2
    assert mod.signal_dbm_label(-70) == "2/4 جيد"


def test_tier_weak(mod):
    assert mod.signal_bars(-76) == 1
    assert mod.signal_bars(-85) == 1
    assert mod.signal_dbm_label(-80) == "1/4 ضعيف"


def test_tier_near_lost(mod):
    assert mod.signal_bars(-86) == 0
    assert mod.signal_bars(-100) == 0
    assert mod.signal_dbm_label(-95) == "0/4 منقطع تقريبًا"


def test_out_of_range_rejected(mod):
    for bad in (-29, -101, 0, -200):
        with pytest.raises(mod.SignalDbmLabelError) as ei:
            mod.signal_bars(bad)
        assert "النطاق" in str(ei.value)


def test_bool_rejected(mod):
    with pytest.raises(mod.SignalDbmLabelError) as ei:
        mod.signal_dbm_label(True)
    assert "عددًا صحيحًا" in str(ei.value)


def test_non_int_rejected(mod):
    for bad in ("-45", -45.0, None, [-45]):
        with pytest.raises(mod.SignalDbmLabelError):
            mod.signal_bars(bad)
