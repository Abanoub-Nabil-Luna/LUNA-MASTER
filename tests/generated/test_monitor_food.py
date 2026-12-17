"""Tests for the food monitor."""

import pytest

from modules.generated.food.monitor_food import MonitorState, stock_monitor


def test_ok_below_all_thresholds():
    m = stock_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = stock_monitor(100)
    states = [m.check(x) for x in (10, 27, 52, 100)]
    assert states == ["ok", "low", "running_out", "running_out"]


def test_last_state_recorded():
    m = stock_monitor(100)
    m.check(52)
    assert m.last_state == "running_out"


def test_invalid_inputs_rejected():
    m = stock_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        stock_monitor(0).check(5)
