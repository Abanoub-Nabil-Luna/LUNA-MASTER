# -*- coding: utf-8 -*-
"""اختبارات فئة كثافة الشاشة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_screen_dpi_tier.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_screen_dpi_tier", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_tiers(mod):
    assert mod.DPI_TIERS == ("منخفض", "قياسي", "عالٍ", "فائق")


def test_ninety_six_low(mod):
    assert mod.screen_dpi_tier(96) == "منخفض"


def test_one_nineteen_low(mod):
    assert mod.screen_dpi_tier(119) == "منخفض"


def test_one_twenty_standard(mod):
    assert mod.screen_dpi_tier(120) == "قياسي"


def test_one_ninety_nine_standard(mod):
    assert mod.screen_dpi_tier(199) == "قياسي"


def test_two_hundred_high(mod):
    assert mod.screen_dpi_tier(200) == "عالٍ"


def test_two_ninety_nine_high(mod):
    assert mod.screen_dpi_tier(299) == "عالٍ"


def test_three_hundred_ultra(mod):
    assert mod.screen_dpi_tier(300) == "فائق"


def test_result_from_tiers_only(mod):
    for d in (72, 96, 150, 250, 400):
        assert mod.screen_dpi_tier(d) in mod.DPI_TIERS


def test_reject_zero(mod):
    with pytest.raises(mod.DpiTierError):
        mod.screen_dpi_tier(0)


def test_reject_negative(mod):
    with pytest.raises(mod.DpiTierError):
        mod.screen_dpi_tier(-96)


def test_reject_bool(mod):
    with pytest.raises(mod.DpiTierError):
        mod.screen_dpi_tier(True)


def test_reject_float(mod):
    with pytest.raises(mod.DpiTierError):
        mod.screen_dpi_tier(96.0)


def test_error_is_value_error(mod):
    assert issubclass(mod.DpiTierError, ValueError)
