# -*- coding: utf-8 -*-
"""اختبارات سياسة البطارية — pytest محلي خالص."""

import pytest

from modules.core.loky_link_battery_policy import (
    BatteryPolicyError,
    batch_cap,
    should_skip_reports,
    sync_decision,
)


def test_normal_sync_allowed():
    d = sync_decision(80, False, False, 30)
    assert d["allowed"] is True and d["deferred"] is False
    assert d["batch_cap"] == 50


def test_saver_blocks():
    d = sync_decision(90, True, True, 10)
    assert d["allowed"] is False and d["deferred"] is False
    assert "توفير الطاقة" in d["reason"]


def test_low_battery_defers():
    d = sync_decision(15, False, False, 10)
    assert d["allowed"] is False and d["deferred"] is True
    assert "بطارية منخفضة" in d["reason"]
    # أثناء الشحن تُسمح حتى مع بطارية منخفضة
    d2 = sync_decision(15, True, False, 10)
    assert d2["allowed"] is True
    assert d2["batch_cap"] == 500


def test_batch_cap_enforced():
    d = sync_decision(80, False, False, 51)
    assert d["allowed"] is False and "الحد" in d["reason"]
    d2 = sync_decision(80, True, False, 501)
    assert d2["allowed"] is False


def test_input_validation():
    with pytest.raises(BatteryPolicyError):
        sync_decision("abc", False, False, 10)
    with pytest.raises(BatteryPolicyError):
        sync_decision(150, False, False, 10)
    with pytest.raises(BatteryPolicyError):
        sync_decision(-1, False, False, 10)
    with pytest.raises(BatteryPolicyError):
        sync_decision(50, False, False, 0)


def test_helpers():
    assert batch_cap(80, False) == 50
    assert batch_cap(80, True) == 500
    assert should_skip_reports(15, False) is True
    assert should_skip_reports(15, True) is False
    assert should_skip_reports(50, False) is False
    with pytest.raises(BatteryPolicyError):
        should_skip_reports(200, False)
