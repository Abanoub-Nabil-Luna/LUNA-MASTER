"""Tests for the travel monitor."""

import pytest

from modules.generated.travel.monitor_travel import MonitorState, prep_monitor


def test_ok_below_all_thresholds():
    m = prep_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = prep_monitor(100)
    states = [m.check(x) for x in (10, 67, 87, 100)]
    assert states == ["ok", "risky", "unprepared", "unprepared"]


def test_last_state_recorded():
    m = prep_monitor(100)
    m.check(87)
    assert m.last_state == "unprepared"


def test_invalid_inputs_rejected():
    m = prep_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        prep_monitor(0).check(5)
