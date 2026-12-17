"""Tests for the finance monitor."""

import pytest

from modules.generated.finance.monitor_finance import MonitorState, budget_monitor


def test_ok_below_all_thresholds():
    m = budget_monitor(100)
    assert m.check(10) == "ok"


def test_threshold_ordering():
    m = budget_monitor(100)
    states = [m.check(x) for x in (10, 77, 92, 100)]
    assert states == ["ok", "warning", "over_budget", "over_budget"]


def test_last_state_recorded():
    m = budget_monitor(100)
    m.check(92)
    assert m.last_state == "over_budget"


def test_invalid_inputs_rejected():
    m = budget_monitor(100)
    with pytest.raises(ValueError):
        m.check(None)
    with pytest.raises(ValueError):
        budget_monitor(0).check(5)
