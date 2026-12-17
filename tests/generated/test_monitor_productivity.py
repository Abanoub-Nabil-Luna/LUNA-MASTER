"""Tests for the productivity monitor."""

import pytest

from modules.generated.productivity.monitor_productivity import MonitorState, backlog_monitor


def test_ok_below_all_thresholds():
    m = backlog_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = backlog_monitor(100)
    states = [m.check(x) for x in (10, 72, 92, 100)]
    assert states == ["ok", "growing", "clogged", "clogged"]


def test_last_state_recorded():
    m = backlog_monitor(100)
    m.check(92)
    assert m.last_state == "clogged"


def test_invalid_inputs_rejected():
    m = backlog_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        backlog_monitor(0).check(5)
