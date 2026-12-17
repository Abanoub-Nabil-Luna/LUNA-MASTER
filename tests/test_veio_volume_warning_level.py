# -*- coding: utf-8 -*-
"""اختبارات مستوى تحذير الصوت — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_volume_warning_level.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_volume_warning_level", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_levels(mod):
    assert mod.VOLUME_WARNING_LEVELS == ("طبيعي", "مرتفع", "خطر على السمع")


def test_zero_normal(mod):
    assert mod.volume_warning_level(0) == "طبيعي"


def test_forty_nine_normal(mod):
    assert mod.volume_warning_level(49) == "طبيعي"


def test_fifty_elevated(mod):
    assert mod.volume_warning_level(50) == "مرتفع"


def test_seventy_nine_elevated(mod):
    assert mod.volume_warning_level(79) == "مرتفع"


def test_eighty_danger(mod):
    assert mod.volume_warning_level(80) == "خطر على السمع"


def test_hundred_danger(mod):
    assert mod.volume_warning_level(100) == "خطر على السمع"


def test_result_from_levels_only(mod):
    for v in range(101):
        assert mod.volume_warning_level(v) in mod.VOLUME_WARNING_LEVELS


def test_reject_negative(mod):
    with pytest.raises(mod.VolumeWarningError):
        mod.volume_warning_level(-1)


def test_reject_above_hundred(mod):
    with pytest.raises(mod.VolumeWarningError):
        mod.volume_warning_level(101)


def test_reject_bool(mod):
    with pytest.raises(mod.VolumeWarningError):
        mod.volume_warning_level(True)


def test_reject_float(mod):
    with pytest.raises(mod.VolumeWarningError):
        mod.volume_warning_level(60.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.VolumeWarningError, ValueError)
