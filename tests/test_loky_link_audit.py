# -*- coding: utf-8 -*-
"""اختبارات سجل التدقيق (pytest)."""

import pytest

from modules.core.loky_link_audit import AuditLog, ACTIONS


def test_record_and_query():
    log = AuditLog()
    log.record(1.0, "pair_granted", "dev1", "allow", "بصمة مطابقة")
    log.record(2.0, "upload_rejected", "dev2", "reject", "امتداد غير معتمد")
    assert len(log.by_actor("dev1")) == 1
    assert log.by_action("upload_rejected")[0].reason == "امتداد غير معتمد"
    assert len(log.denials()) == 1


def test_unknown_action_rejected():
    log = AuditLog()
    with pytest.raises(ValueError):
        log.record(0.0, "hack", "dev", "allow")
    with pytest.raises(ValueError):
        log.by_action("hack")


def test_empty_actor_rejected():
    with pytest.raises(ValueError):
        AuditLog().record(0.0, "pair_granted", "", "allow")


def test_reason_truncated():
    log = AuditLog()
    e = log.record(0.0, "quota_blocked", "dev", "block", "س" * 200)
    assert len(e.reason) <= 120
    assert e.reason.endswith("…")


def test_cap_evicts_oldest():
    log = AuditLog(max_entries=3)
    for i in range(5):
        log.record(float(i), "consent_granted", "u%d" % i, "allow")
    assert log.size() == 3
    assert log.by_actor("u0") == [] and log.by_actor("u4") != []


def test_export_text():
    log = AuditLog()
    log.record(5.0, "pair_denied", "devX", "deny", "بصمة مختلفة")
    text = log.export_text()
    assert text == "5|pair_denied|devX|deny"
    assert log.export_text(limit=0) == ""


def test_actions_table():
    assert "upload_rejected" in ACTIONS
    assert "hack" not in ACTIONS


def test_clear():
    log = AuditLog()
    log.record(0.0, "pair_granted", "d", "allow")
    log.clear()
    assert log.size() == 0
