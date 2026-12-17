"""Tests for the time monitor."""

import pytest

from modules.generated.time.monitor_time import MonitorState, schedule_monitor


def test_ok_below_all_thresholds():
    m = schedule_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = schedule_monitor(100)
    states = [m.check(x) for x in (10, 77, 92, 100)]
    assert states == ["ok", "tight", "overbooked", "overbooked"]


def test_last_state_recorded():
    m = schedule_monitor(100)
    m.check(92)
    assert m.last_state == "overbooked"


def test_invalid_inputs_rejected():
    m = schedule_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        schedule_monitor(0).check(5)
