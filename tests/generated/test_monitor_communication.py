"""Tests for the communication monitor."""

import pytest

from modules.generated.communication.monitor_communication import MonitorState, inbox_monitor


def test_ok_below_all_thresholds():
    m = inbox_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = inbox_monitor(100)
    states = [m.check(x) for x in (10, 72, 92, 100)]
    assert states == ["ok", "elevated", "overload", "overload"]


def test_last_state_recorded():
    m = inbox_monitor(100)
    m.check(92)
    assert m.last_state == "overload"


def test_invalid_inputs_rejected():
    m = inbox_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        inbox_monitor(0).check(5)
