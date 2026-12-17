# -*- coding: utf-8 -*-
"""اختبارات بقايا التهدئة (veio_throttle_cooldown_left) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_throttle_cooldown_left.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_throttle_cooldown_left", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_mid_cooldown(mod):
    result = mod.cooldown_left(1000, 400)
    assert result["remaining_ms"] == 600
    assert result["ready"] is False


def test_exact_ready(mod):
    result = mod.cooldown_left(1000, 1000)
    assert result["remaining_ms"] == 0
    assert result["ready"] is True


def test_over_elapsed_ready(mod):
    result = mod.cooldown_left(500, 900)
    assert result["remaining_ms"] == 0
    assert result["ready"] is True


def test_zero_elapsed(mod):
    result = mod.cooldown_left(300, 0)
    assert result["remaining_ms"] == 300
    assert result["ready"] is False


def test_zero_cooldown_ready(mod):
    result = mod.cooldown_left(0, 0)
    assert result["remaining_ms"] == 0
    assert result["ready"] is True


def test_result_keys(mod):
    result = mod.cooldown_left(100, 50)
    assert set(result.keys()) == {"remaining_ms", "ready"}


def test_reject_negative_cooldown(mod):
    with pytest.raises(mod.CooldownLeftError):
        mod.cooldown_left(-1, 0)


def test_reject_negative_elapsed(mod):
    with pytest.raises(mod.CooldownLeftError):
        mod.cooldown_left(100, -5)


def test_message_mentions_non_negative(mod):
    with pytest.raises(mod.CooldownLeftError) as excinfo:
        mod.cooldown_left(-100, 0)
    assert "سالب" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.CooldownLeftError):
        mod.cooldown_left(True, 0)


def test_reject_non_int(mod):
    with pytest.raises(mod.CooldownLeftError):
        mod.cooldown_left("100", 0)


def test_error_is_value_error(mod):
    assert issubclass(mod.CooldownLeftError, ValueError)
