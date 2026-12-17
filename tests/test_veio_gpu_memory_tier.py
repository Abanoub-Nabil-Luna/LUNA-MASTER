# -*- coding: utf-8 -*-
"""اختبارات فئة ذاكرة الرسوميات — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_gpu_memory_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_gpu_memory_tier", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_tiers(mod):
    assert mod.GPU_MEMORY_TIERS == ("أساسي", "متوسط", "عالٍ", "فائق")


def test_two_basic(mod):
    assert mod.gpu_memory_tier(2) == "أساسي"


def test_three_basic(mod):
    assert mod.gpu_memory_tier(3) == "أساسي"


def test_four_mid(mod):
    assert mod.gpu_memory_tier(4) == "متوسط"


def test_seven_mid(mod):
    assert mod.gpu_memory_tier(7) == "متوسط"


def test_eight_high(mod):
    assert mod.gpu_memory_tier(8) == "عالٍ"


def test_fifteen_high(mod):
    assert mod.gpu_memory_tier(15) == "عالٍ"


def test_sixteen_ultra(mod):
    assert mod.gpu_memory_tier(16) == "فائق"


def test_result_from_tiers_only(mod):
    for gb in (1, 2, 6, 12, 24):
        assert mod.gpu_memory_tier(gb) in mod.GPU_MEMORY_TIERS


def test_reject_zero(mod):
    with pytest.raises(mod.GpuMemoryError):
        mod.gpu_memory_tier(0)


def test_reject_negative(mod):
    with pytest.raises(mod.GpuMemoryError):
        mod.gpu_memory_tier(-4)


def test_reject_bool(mod):
    with pytest.raises(mod.GpuMemoryError):
        mod.gpu_memory_tier(True)


def test_reject_float(mod):
    with pytest.raises(mod.GpuMemoryError):
        mod.gpu_memory_tier(8.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.GpuMemoryError, ValueError)
