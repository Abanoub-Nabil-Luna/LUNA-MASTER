# -*- coding: utf-8 -*-
"""اختبارات بوابة الخصوصية (pytest)."""

import pytest

from modules.core.loky_link_privacy_gate import (
    CONSENT_KEYS,
    ConsentDecision,
    PrivacyGate,
    redact_for_display,
)


def test_missing_consent_denies_by_default():
    gate = PrivacyGate()
    assert gate.decide("push_notifications") == ConsentDecision.MISSING
    assert gate.allowed("push_notifications") is False


def test_explicit_grant_and_revoke():
    gate = PrivacyGate()
    gate.ask("push_notifications", True, 100.0)
    assert gate.allowed("push_notifications") is True
    assert gate.revoke("push_notifications") is True
    assert gate.allowed("push_notifications") is False
    assert gate.revoke("push_notifications") is False


def test_explicit_denial_sticky():
    gate = PrivacyGate()
    gate.ask("local_analytics", False, 100.0)
    assert gate.decide("local_analytics") == ConsentDecision.DENIED
    assert gate.allowed("local_analytics") is False


def test_unknown_key_rejected():
    gate = PrivacyGate()
    with pytest.raises(ValueError):
        gate.ask("unknown_key", True, 0.0)
    with pytest.raises(ValueError):
        gate.revoke("unknown_key")
    with pytest.raises(ValueError):
        gate.should_reask("unknown_key")


def test_all_keys_known():
    assert CONSENT_KEYS == {"push_notifications", "message_content", "local_analytics", "attachment_thumbs"}


def test_reask_policy():
    gate_reask = PrivacyGate(require_reask_on_change=True)
    gate_reask.ask("message_content", False, 0.0)
    assert gate_reask.should_reask("message_content") is True
    gate_no = PrivacyGate(require_reask_on_change=False)
    gate_no.ask("message_content", False, 0.0)
    assert gate_no.should_reask("message_content") is False
    assert gate_no.should_reask("message_content") is False
    assert gate_no.should_reask("local_analytics") is True  # غير مسؤول أصلًا


def test_snapshot_covers_all():
    gate = PrivacyGate()
    gate.ask("push_notifications", True, 0.0)
    snap = gate.snapshot()
    assert set(snap) == CONSENT_KEYS
    assert snap["push_notifications"] == "ممنوح"
    assert snap["local_analytics"] == "غير مسؤول"


def test_redact():
    assert redact_for_display("") == ""
    assert redact_for_display("ab") == "ab"
    assert redact_for_display("رسالة سرية طويلة").startswith("رس")
    assert "•" in redact_for_display("نص أطول")
    assert redact_for_display("عنوان", keep_chars=0).startswith("•")
    with pytest.raises(ValueError):
        redact_for_display("x", keep_chars=-1)
