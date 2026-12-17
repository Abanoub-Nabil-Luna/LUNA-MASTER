"""Tests for the learning monitor."""

import pytest

from modules.generated.learning.monitor_learning import MonitorState, pace_monitor


def test_ok_below_all_thresholds():
    m = pace_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = pace_monitor(100)
    states = [m.check(x) for x in (10, 62, 82, 100)]
    assert states == ["ok", "slowing", "behind", "behind"]


def test_last_state_recorded():
    m = pace_monitor(100)
    m.check(82)
    assert m.last_state == "behind"


def test_invalid_inputs_rejected():
    m = pace_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        pace_monitor(0).check(5)
