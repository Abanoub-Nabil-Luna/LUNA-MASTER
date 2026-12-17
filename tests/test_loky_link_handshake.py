# -*- coding: utf-8 -*-
"""اختبارات المصافحة (pytest)."""

import pytest

from modules.core.loky_link_handshake import (
    KNOWN_CAPABILITIES,
    ClientHello,
    ProtocolHandshake,
)


def caps(*names: str) -> frozenset[str]:
    return frozenset(names)


def test_compatible_with_shared_caps():
    h = ProtocolHandshake(server_protocol=5, server_capabilities=caps("attachments", "voice", "sync"))
    r = h.negotiate(ClientHello(4, caps("attachments", "presence")))
    assert r.accepted
    assert r.shared_capabilities == {"attachments"}
    assert "متوافق" in r.message


def test_too_old():
    h = ProtocolHandshake()
    r = h.negotiate(ClientHello(1, caps("sync")))
    assert not r.accepted
    assert "أقدم" in r.message


def test_too_new():
    h = ProtocolHandshake()
    r = h.negotiate(ClientHello(6, caps("sync")))
    assert not r.accepted
    assert "أحدث" in r.message


def test_gap_enforced():
    # النطاق 2..5 والفرق المسموح 2: عميل 2 مع خادم 5 = فرق 3 → رفض
    h = ProtocolHandshake(server_protocol=5)
    r = h.negotiate(ClientHello(2, caps("sync")))
    assert not r.accepted
    assert "كبير جدًا" in r.message


def test_no_shared_caps_rejected():
    h = ProtocolHandshake(server_protocol=4, server_capabilities=caps("voice"))
    r = h.negotiate(ClientHello(4, caps("sync", "presence")))
    assert not r.accepted
    assert "لا قدرات مشتركة" in r.message


def test_client_validation():
    with pytest.raises(ValueError):
        ClientHello(0, caps("sync")).validate()
    with pytest.raises(ValueError):
        ClientHello(100, caps("sync")).validate()
    with pytest.raises(ValueError):
        ClientHello(3, caps("hack")).validate()


def test_server_validation():
    with pytest.raises(ValueError):
        ProtocolHandshake(server_protocol=1)
    with pytest.raises(ValueError):
        ProtocolHandshake(server_capabilities=caps("bogus"))


def test_known_capabilities_table():
    assert KNOWN_CAPABILITIES == {"attachments", "voice", "notifications", "sync", "presence"}
