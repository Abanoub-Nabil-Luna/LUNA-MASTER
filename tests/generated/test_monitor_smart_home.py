"""Tests for the smart_home monitor."""

import pytest

from modules.generated.smart_home.monitor_smart_home import MonitorState, usage_monitor


def test_ok_below_all_thresholds():
    m = usage_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = usage_monitor(100)
    states = [m.check(x) for x in (10, 72, 92, 100)]
    assert states == ["ok", "rising", "spike", "spike"]


def test_last_state_recorded():
    m = usage_monitor(100)
    m.check(92)
    assert m.last_state == "spike"


def test_invalid_inputs_rejected():
    m = usage_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        usage_monitor(0).check(5)
