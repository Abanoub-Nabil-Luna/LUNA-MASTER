# -*- coding: utf-8 -*-
"""اختبارات المصافحة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_peer_handshake import (
    HandshakeError,
    handshake,
    negotiate_version,
    parse_capabilities,
)


def test_version_negotiation():
    assert negotiate_version(3) == (3, "")
    assert negotiate_version(2) == (2, "")
    assert negotiate_version(4) == (3, "")   # فرق 1 مقبول → يتفق على 3
    v, why = negotiate_version(5)
    assert v == 0 and "أبعد" in why
    v2, why2 = negotiate_version(0)
    assert v2 == 0 and "أقدم" in why2
    v3, why3 = negotiate_version("abc")
    assert v3 == 0 and "غير رقمي" in why3
    v4, why4 = negotiate_version(None)
    assert v4 == 0


def test_parse_capabilities():
    assert parse_capabilities("attachments,quiet_hours") == ["attachments", "quiet_hours"]
    assert parse_capabilities(["push_notify", "bogus", "push_notify"]) == ["push_notify"]
    assert parse_capabilities(None) == []
    assert parse_capabilities("") == []
    with pytest.raises(HandshakeError):
        parse_capabilities(42)


def test_handshake_happy():
    msg = {"device_id": "d1", "version": 2, "capabilities": "attachments,voice_notes"}
    r = handshake(msg)
    assert r["accepted"] is True
    assert r["version"] == 2
    assert r["capabilities"] == ["attachments", "voice_notes"]
    assert r["reason"] == ""


def test_handshake_rejections():
    r1 = handshake({"version": 2})  # بلا معرف
    assert r1["accepted"] is False and "معرّف" in r1["reason"]
    r2 = handshake({"device_id": "x" * 100, "version": 2})
    assert r2["accepted"] is False
    r3 = handshake({"device_id": "d2", "version": 99})
    assert r3["accepted"] is False and "أبعد" in r3["reason"]
    with pytest.raises(HandshakeError):
        handshake("ليست رسالة")
