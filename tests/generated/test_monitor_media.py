"""Tests for the media monitor."""

import pytest

from modules.generated.media.monitor_media import MonitorState, queue_monitor


def test_ok_below_all_thresholds():
    m = queue_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = queue_monitor(100)
    states = [m.check(x) for x in (10, 72, 92, 100)]
    assert states == ["ok", "large", "overflow", "overflow"]


def test_last_state_recorded():
    m = queue_monitor(100)
    m.check(92)
    assert m.last_state == "overflow"


def test_invalid_inputs_rejected():
    m = queue_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        queue_monitor(0).check(5)
