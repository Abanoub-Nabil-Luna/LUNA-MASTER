"""Tests for the fitness monitor."""

import pytest

from modules.generated.fitness.monitor_fitness import MonitorState, load_monitor


def test_ok_below_all_thresholds():
    m = load_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = load_monitor(100)
    states = [m.check(x) for x in (10, 82, 97, 100)]
    assert states == ["ok", "heavy", "overtraining", "overtraining"]


def test_last_state_recorded():
    m = load_monitor(100)
    m.check(97)
    assert m.last_state == "overtraining"


def test_invalid_inputs_rejected():
    m = load_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        load_monitor(0).check(5)
