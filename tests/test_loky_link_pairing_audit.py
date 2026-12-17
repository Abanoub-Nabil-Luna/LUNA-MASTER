# -*- coding: utf-8 -*-
"""اختبارات سجل تدقيق الإقران — pytest محلي خالص."""

import pytest

from modules.core.loky_link_pairing_audit import PairingAuditLog, PairingAuditError


def test_record_and_read():
    log = PairingAuditLog()
    log.record("pair_start", "d1", 100)
    log.record("pair_success", "d1", 200, "تم")
    evs = log.latest_first()
    assert evs[0]["action"] == "pair_success"
    assert evs[0]["detail"] == "تم"
    assert evs[1]["action"] == "pair_start"
    assert log.latest_first(0) == []
    assert log.size() == 2


def test_unknown_action_rejected():
    log = PairingAuditLog()
    with pytest.raises(PairingAuditError):
        log.record("hack", "d1", 1)
    with pytest.raises(PairingAuditError):
        log.record("", "d1", 1)
    with pytest.raises(PairingAuditError):
        log.record("revoke", "", 1)     # معرف فارغ
    with pytest.raises(PairingAuditError):
        log.record("revoke", "x" * 65, 1)  # معرف طويل
    with pytest.raises(PairingAuditError):
        log.count_action("bogus")


def test_capacity_drops_oldest():
    log = PairingAuditLog(capacity=10)
    for i in range(12):
        log.record("pair_start", "d" + str(i % 3), i)
    assert log.size() == 10
    evs = log.latest_first()
    assert evs[0]["ts"] == 11  # الأحدث
    assert evs[-1]["ts"] == 2  # الأقدمين أُسقطا


def test_for_device_and_counts():
    log = PairingAuditLog()
    log.record("pair_start", "d1", 1)
    log.record("pair_failed", "d1", 2)
    log.record("pair_start", "d2", 3)
    log.record("revoke", "d1", 4)
    assert [e["action"] for e in log.for_device("d1")] == ["revoke", "pair_failed", "pair_start"]
    assert log.for_device("ghost") == []
    assert log.count_action("pair_start") == 2
    assert log.count_action("revoke") == 1
