# -*- coding: utf-8 -*-
"""اختبارات وسم نمط الطاقة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_power_mode_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_power_mode_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_modes(mod):
    assert set(mod.POWER_MODES.keys()) == {"performance", "balanced", "saver"}


def test_performance_label(mod):
    assert mod.power_mode_label("performance") == "أداء"


def test_balanced_label(mod):
    assert mod.power_mode_label("balanced") == "متوازن"


def test_saver_label(mod):
    assert mod.power_mode_label("saver") == "موفر"


def test_result_from_table_only(mod):
    for key in mod.POWER_MODES:
        assert mod.power_mode_label(key) == mod.POWER_MODES[key]


def test_reject_unknown(mod):
    with pytest.raises(mod.PowerModeError):
        mod.power_mode_label("turbo")


def test_unknown_message_has_code(mod):
    with pytest.raises(mod.PowerModeError) as excinfo:
        mod.power_mode_label("turbo")
    assert "turbo" in str(excinfo.value)


def test_reject_empty(mod):
    with pytest.raises(mod.PowerModeError):
        mod.power_mode_label("")


def test_reject_uppercase(mod):
    with pytest.raises(mod.PowerModeError):
        mod.power_mode_label("SAVER")


def test_reject_non_str(mod):
    with pytest.raises(mod.PowerModeError):
        mod.power_mode_label(3)


def test_reject_none(mod):
    with pytest.raises(mod.PowerModeError):
        mod.power_mode_label(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.PowerModeError, ValueError)
