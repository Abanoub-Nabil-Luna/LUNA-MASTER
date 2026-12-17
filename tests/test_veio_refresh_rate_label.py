# -*- coding: utf-8 -*-
"""اختبارات وسم معدل التحديث — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_refresh_rate_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_refresh_rate_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_sixty_standard(mod):
    assert mod.refresh_rate_label(60) == "قياسي"


def test_seventy_five_smooth(mod):
    assert mod.refresh_rate_label(75) == "سلس"


def test_ninety_smooth(mod):
    assert mod.refresh_rate_label(90) == "سلس"


def test_one_twenty_ultra(mod):
    assert mod.refresh_rate_label(120) == "فائق"


def test_one_forty_four_ultra(mod):
    assert mod.refresh_rate_label(144) == "فائق"


def test_seven_seven_uncommon(mod):
    assert mod.refresh_rate_label(77) == "غير شائع"


def test_result_from_known_labels(mod):
    for hz in (30, 60, 75, 90, 120, 144, 165):
        assert mod.refresh_rate_label(hz) in mod.KNOWN_REFRESH_LABELS


def test_reject_zero(mod):
    with pytest.raises(mod.RefreshRateError):
        mod.refresh_rate_label(0)


def test_reject_negative(mod):
    with pytest.raises(mod.RefreshRateError):
        mod.refresh_rate_label(-60)


def test_reject_bool(mod):
    with pytest.raises(mod.RefreshRateError):
        mod.refresh_rate_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.RefreshRateError):
        mod.refresh_rate_label(60.0)


def test_reject_str(mod):
    with pytest.raises(mod.RefreshRateError):
        mod.refresh_rate_label("60")


def test_error_is_value_error(mod):
    assert issubclass(mod.RefreshRateError, ValueError)
