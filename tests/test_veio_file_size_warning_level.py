# -*- coding: utf-8 -*-
"""اختبارات تحذير الحجم (veio_file_size_warning_level) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_file_size_warning_level.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_file_size_warning_level", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_mb_constant(mod):
    assert mod.MB == 1048576


def test_zero_ok(mod):
    assert mod.warning_level(0) == "سليم"


def test_one_mb_boundary(mod):
    assert mod.warning_level(mod.MB) == "سليم"


def test_just_over_one_mb(mod):
    assert mod.warning_level(mod.MB + 1) == "كبير"


def test_ten_mb_boundary(mod):
    assert mod.warning_level(10 * mod.MB) == "كبير"


def test_just_over_ten_mb(mod):
    assert mod.warning_level(10 * mod.MB + 1) == "ضخم"


def test_hundred_mb_boundary(mod):
    assert mod.warning_level(100 * mod.MB) == "ضخم"


def test_just_over_hundred_mb(mod):
    assert mod.warning_level(100 * mod.MB + 1) == "مرفوض"


def test_result_from_levels_only(mod):
    levels = {"سليم", "كبير", "ضخم", "مرفوض"}
    for size in (0, 500000, 5000000, 50000000, 500000000):
        assert mod.warning_level(size) in levels


def test_reject_negative(mod):
    with pytest.raises(mod.FileSizeWarningError):
        mod.warning_level(-1)


def test_message_mentions_non_negative(mod):
    with pytest.raises(mod.FileSizeWarningError) as excinfo:
        mod.warning_level(-100)
    assert "سالب" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.FileSizeWarningError):
        mod.warning_level(True)


def test_reject_float(mod):
    with pytest.raises(mod.FileSizeWarningError):
        mod.warning_level(1.5 * mod.MB)


def test_reject_non_int(mod):
    with pytest.raises(mod.FileSizeWarningError):
        mod.warning_level("1MB")


def test_error_is_value_error(mod):
    assert issubclass(mod.FileSizeWarningError, ValueError)
