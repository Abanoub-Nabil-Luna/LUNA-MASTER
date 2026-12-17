# -*- coding: utf-8 -*-
"""اختبارات تقييد فترة النبضة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_heartbeat_interval_clamp.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_heartbeat_interval_clamp", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_valid_unchanged(mod):
    assert mod.clamp_heartbeat_interval(30) == {"value": 30, "changed": False}


def test_below_min_raises(mod):
    assert mod.clamp_heartbeat_interval(1) == {"value": 5, "changed": True}


def test_above_max_lowers(mod):
    assert mod.clamp_heartbeat_interval(999) == {"value": 300, "changed": True}


def test_min_exact_unchanged(mod):
    assert mod.clamp_heartbeat_interval(5) == {"value": 5, "changed": False}


def test_max_exact_unchanged(mod):
    assert mod.clamp_heartbeat_interval(300) == {"value": 300, "changed": False}


def test_result_keys_fixed(mod):
    result = mod.clamp_heartbeat_interval(10)
    assert set(result.keys()) == {"value", "changed"}


def test_value_always_in_bounds(mod):
    for s in (0, 3, 5, 60, 299, 300, 10000):
        assert 5 <= mod.clamp_heartbeat_interval(s)["value"] <= 300


def test_changed_matches_movement(mod):
    for s in (0, 3, 4):
        assert mod.clamp_heartbeat_interval(s)["changed"] is True
    for s in (5, 60, 300):
        assert mod.clamp_heartbeat_interval(s)["changed"] is False


def test_reject_zero(mod):
    result = mod.clamp_heartbeat_interval(0)
    assert result["value"] == 5


def test_reject_negative_raises_flag(mod):
    assert mod.clamp_heartbeat_interval(-10)["changed"] is True


def test_reject_bool(mod):
    with pytest.raises(mod.HeartbeatClampError):
        mod.clamp_heartbeat_interval(True)


def test_reject_float(mod):
    with pytest.raises(mod.HeartbeatClampError):
        mod.clamp_heartbeat_interval(30.5)


def test_reject_str(mod):
    with pytest.raises(mod.HeartbeatClampError):
        mod.clamp_heartbeat_interval("30")


def test_error_is_value_error(mod):
    assert issubclass(mod.HeartbeatClampError, ValueError)
