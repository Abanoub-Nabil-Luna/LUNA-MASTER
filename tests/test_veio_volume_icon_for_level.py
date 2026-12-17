# -*- coding: utf-8 -*-
"""اختبارات وسم أيقونة الصوت — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_volume_icon_for_level.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_volume_icon_for_level", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_icons(mod):
    assert mod.VOLUME_ICONS == ("صامت", "منخفض", "متوسط", "عالٍ")


def test_zero_muted(mod):
    assert mod.volume_icon_for_level(0) == "صامت"


def test_one_low(mod):
    assert mod.volume_icon_for_level(1) == "منخفض"


def test_thirty_three_low(mod):
    assert mod.volume_icon_for_level(33) == "منخفض"


def test_thirty_four_medium(mod):
    assert mod.volume_icon_for_level(34) == "متوسط"


def test_sixty_six_medium(mod):
    assert mod.volume_icon_for_level(66) == "متوسط"


def test_sixty_seven_high(mod):
    assert mod.volume_icon_for_level(67) == "عالٍ"


def test_hundred_high(mod):
    assert mod.volume_icon_for_level(100) == "عالٍ"


def test_result_from_icons_only(mod):
    for v in range(101):
        assert mod.volume_icon_for_level(v) in mod.VOLUME_ICONS


def test_reject_negative(mod):
    with pytest.raises(mod.VolumeIconError):
        mod.volume_icon_for_level(-1)


def test_reject_above_hundred(mod):
    with pytest.raises(mod.VolumeIconError):
        mod.volume_icon_for_level(101)


def test_reject_bool(mod):
    with pytest.raises(mod.VolumeIconError):
        mod.volume_icon_for_level(True)


def test_reject_float(mod):
    with pytest.raises(mod.VolumeIconError):
        mod.volume_icon_for_level(50.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.VolumeIconError, ValueError)
