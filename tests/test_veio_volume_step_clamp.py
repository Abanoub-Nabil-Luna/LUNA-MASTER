# -*- coding: utf-8 -*-
"""اختبارات مشبك الصوت (veio_volume_step_clamp) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_volume_step_clamp.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_volume_step_clamp", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_step_value(mod):
    assert mod.STEP == 5


def test_step_up_middle(mod):
    assert mod.volume_step(50, "up") == 55


def test_step_down_middle(mod):
    assert mod.volume_step(50, "down") == 45


def test_clamp_at_max(mod):
    assert mod.volume_step(95, "up") == 100


def test_clamp_at_max_over(mod):
    assert mod.volume_step(98, "up") == 100


def test_clamp_at_min(mod):
    assert mod.volume_step(3, "down") == 0


def test_zero_down_stays_zero(mod):
    assert mod.volume_step(0, "down") == 0


def test_hundred_up_stays_hundred(mod):
    assert mod.volume_step(100, "up") == 100


def test_result_always_in_range(mod):
    for level in (0, 7, 25, 50, 88, 100):
        assert 0 <= mod.volume_step(level, "up") <= 100
        assert 0 <= mod.volume_step(level, "down") <= 100


def test_reject_level_101(mod):
    with pytest.raises(mod.VolumeClampError):
        mod.volume_step(101, "up")


def test_reject_negative_level(mod):
    with pytest.raises(mod.VolumeClampError):
        mod.volume_step(-1, "down")


def test_reject_unknown_direction(mod):
    with pytest.raises(mod.VolumeClampError):
        mod.volume_step(50, "left")


def test_message_mentions_directions(mod):
    with pytest.raises(mod.VolumeClampError) as excinfo:
        mod.volume_step(50, "sideways")
    assert "up" in str(excinfo.value)


def test_reject_bool_level(mod):
    with pytest.raises(mod.VolumeClampError):
        mod.volume_step(True, "up")


def test_reject_non_int_level(mod):
    with pytest.raises(mod.VolumeClampError):
        mod.volume_step("50", "up")


def test_error_is_value_error(mod):
    assert issubclass(mod.VolumeClampError, ValueError)
