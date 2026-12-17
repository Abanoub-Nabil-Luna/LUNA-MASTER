"""Tests for the health monitor."""

import pytest

from modules.generated.health.monitor_health import MonitorState, readings_monitor


def test_ok_below_all_thresholds():
    m = readings_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = readings_monitor(100)
    states = [m.check(x) for x in (10, 72, 92, 100)]
    assert states == ["ok", "watch", "high", "high"]


def test_last_state_recorded():
    m = readings_monitor(100)
    m.check(92)
    assert m.last_state == "high"


def test_invalid_inputs_rejected():
    m = readings_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        readings_monitor(0).check(5)
