# -*- coding: utf-8 -*-
"""اختبارات فئة حمل المعالج — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_cpu_load_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_cpu_load_tier", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_tiers(mod):
    assert mod.CPU_LOAD_TIERS == ("هادئ", "معتدل", "مرتفع", "مشبع")


def test_zero_idle(mod):
    assert mod.cpu_load_tier(0) == "هادئ"


def test_twenty_nine_idle(mod):
    assert mod.cpu_load_tier(29) == "هادئ"


def test_thirty_moderate(mod):
    assert mod.cpu_load_tier(30) == "معتدل"


def test_fifty_nine_moderate(mod):
    assert mod.cpu_load_tier(59) == "معتدل"


def test_sixty_high(mod):
    assert mod.cpu_load_tier(60) == "مرتفع"


def test_eighty_four_high(mod):
    assert mod.cpu_load_tier(84) == "مرتفع"


def test_eighty_five_saturated(mod):
    assert mod.cpu_load_tier(85) == "مشبع"


def test_hundred_saturated(mod):
    assert mod.cpu_load_tier(100) == "مشبع"


def test_result_from_tiers_only(mod):
    for v in range(101):
        assert mod.cpu_load_tier(v) in mod.CPU_LOAD_TIERS


def test_reject_negative(mod):
    with pytest.raises(mod.CpuLoadError):
        mod.cpu_load_tier(-1)


def test_reject_above_hundred(mod):
    with pytest.raises(mod.CpuLoadError):
        mod.cpu_load_tier(101)


def test_reject_bool(mod):
    with pytest.raises(mod.CpuLoadError):
        mod.cpu_load_tier(True)


def test_reject_float(mod):
    with pytest.raises(mod.CpuLoadError):
        mod.cpu_load_tier(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.CpuLoadError, ValueError)
