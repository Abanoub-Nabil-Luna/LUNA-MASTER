"""Tests for the shopping monitor."""

import pytest

from modules.generated.shopping.monitor_shopping import MonitorState, spend_monitor


def test_ok_below_all_thresholds():
    m = spend_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = spend_monitor(100)
    states = [m.check(x) for x in (10, 77, 92, 100)]
    assert states == ["ok", "watch", "overspend", "overspend"]


def test_last_state_recorded():
    m = spend_monitor(100)
    m.check(92)
    assert m.last_state == "overspend"


def test_invalid_inputs_rejected():
    m = spend_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        spend_monitor(0).check(5)
