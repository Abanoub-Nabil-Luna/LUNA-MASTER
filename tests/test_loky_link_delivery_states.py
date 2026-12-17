# -*- coding: utf-8 -*-
"""اختبارات حالات التسليم — pytest محلي خالص."""

import pytest

from modules.core.loky_link_delivery_states import DeliveryError, DeliveryStates


def test_happy_path():
    d = DeliveryStates()
    with pytest.raises(DeliveryError):
        d.mark("m1", "read")  # أول حالة يجب sent
    assert d.mark("m1", "sent") == "sent"
    assert d.mark("m1", "delivered") == "delivered"
    assert d.mark("m1", "read") == "read"
    assert d.is_terminal("m1") is True
    with pytest.raises(DeliveryError):
        d.mark("m1", "sent")  # من نهائي لا رجوع


def test_failed_and_retry():
    d = DeliveryStates()
    d.mark("m1", "sent")
    assert d.mark("m1", "failed") == "failed"
    assert d.retry("m1") == "sent"
    assert d.mark("m1", "cancelled") == "cancelled"
    assert d.is_terminal("m1") is True
    d2 = DeliveryStates()
    d2.mark("m2", "sent")
    d2.mark("m2", "delivered")
    with pytest.raises(DeliveryError):
        d2.mark("m2", "cancelled")  # من delivered لا إلغاء


def test_illegal_jumps():
    d = DeliveryStates()
    d.mark("m1", "sent")
    with pytest.raises(DeliveryError):
        d.mark("m1", "read")  # قفز فوق delivered
    with pytest.raises(DeliveryError):
        d.mark("m1", "bogus")
    with pytest.raises(DeliveryError):
        d.mark("", "sent")
    with pytest.raises(DeliveryError):
        d.mark("x" * 65, "sent")


def test_counts():
    d = DeliveryStates()
    d.mark("a", "sent")
    d.mark("b", "sent")
    d.mark("b", "delivered")
    d.mark("c", "sent")
    d.mark("c", "failed")
    c = d.counts()
    assert c["sent"] == 1 and c["delivered"] == 1 and c["failed"] == 1
    assert c["read"] == 0 and c["cancelled"] == 0
    assert d.state_of("ghost") is None
