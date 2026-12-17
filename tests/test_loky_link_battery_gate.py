# -*- coding: utf-8 -*-
"""اختبارات بوابة البطارية وخطة التعويض (pytest)."""

import pytest

from modules.core.loky_link_battery_gate import (
    BackoffPlan,
    BatteryGate,
    PowerMode,
    PowerReport,
)


def test_mode_selection():
    gate = BatteryGate()
    assert gate.mode_for(PowerReport(80, True, False)) == PowerMode.CHARGING
    assert gate.mode_for(PowerReport(80, False, False)) == PowerMode.FULL
    assert gate.mode_for(PowerReport(35, False, False)) == PowerMode.MID
    assert gate.mode_for(PowerReport(10, False, False)) == PowerMode.LOW
    assert gate.mode_for(PowerReport(90, False, True)) == PowerMode.SAVER


def test_saver_overrides_charging():
    gate = BatteryGate()
    assert gate.mode_for(PowerReport(100, True, True)) == PowerMode.SAVER


def test_budgets():
    gate = BatteryGate(full_budget=500, mid_budget=200, low_budget=50)
    assert gate.budget_for(PowerReport(80, True, False)) == 500
    assert gate.budget_for(PowerReport(35, False, False)) == 200
    assert gate.budget_for(PowerReport(10, False, False)) == 50
    assert gate.budget_for(PowerReport(90, False, True)) == 50


def test_allow_within_and_split_over():
    gate = BatteryGate(low_budget=50)
    ok, granted = gate.allow_sync(PowerReport(10, False, False), 30)
    assert ok and granted == 30
    ok, granted = gate.allow_sync(PowerReport(10, False, False), 120)
    assert ok and granted == 50
    gate0 = BatteryGate(low_budget=0)
    ok, granted = gate0.allow_sync(PowerReport(5, False, False), 10)
    assert not ok and granted == 0


def test_invalid_report_rejected():
    gate = BatteryGate()
    with pytest.raises(ValueError):
        gate.mode_for(PowerReport(150, False, False))


def test_zero_or_negative_items_denied():
    gate = BatteryGate()
    ok, granted = gate.allow_sync(PowerReport(90, False, False), 0)
    assert not ok and granted == 0


def test_bad_budget_rejected():
    with pytest.raises(ValueError):
        BatteryGate(full_budget=-1)


def test_backoff_progression_and_cap():
    plan = BackoffPlan(base_seconds=30, max_seconds=600)
    assert plan.delay_for(0) == 0
    assert plan.delay_for(1) == 30
    assert plan.delay_for(2) == 60
    assert plan.delay_for(3) == 120
    assert plan.delay_for(10) == 600  # السقف
    assert plan.reset_after_success() == 0


def test_backoff_invalid():
    with pytest.raises(ValueError):
        BackoffPlan(base_seconds=0)
    with pytest.raises(ValueError):
        BackoffPlan(base_seconds=100, max_seconds=50)
