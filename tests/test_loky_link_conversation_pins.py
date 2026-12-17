# -*- coding: utf-8 -*-
"""اختبارات pytest النقية للوحة تثبيت المحادثات."""
import pytest
from datetime import datetime, timezone

from modules.core.loky_link_conversation_pins import ConversationPinBoard

T1 = datetime(2025, 1, 1, 10, 0, tzinfo=timezone.utc)
T2 = datetime(2025, 1, 2, 10, 0, tzinfo=timezone.utc)
T3 = datetime(2025, 1, 3, 10, 0, tzinfo=timezone.utc)


def test_pin_and_order_newest_first():
    b = ConversationPinBoard()
    b.pin("a", T1)
    b.pin("b", T2)
    b.pin("c", T3)
    assert b.ids_ordered() == ["c", "b", "a"]


def test_max_pins_evicts_oldest():
    b = ConversationPinBoard(max_pins=2)
    b.pin("a", T1)
    b.pin("b", T2)
    evicted = b.pin("c", T3)
    assert evicted == "a"
    assert b.ids_ordered() == ["c", "b"]


def test_repin_moves_to_front():
    b = ConversationPinBoard()
    b.pin("a", T1)
    b.pin("b", T2)
    b.pin("a", T3)
    assert b.ids_ordered() == ["a", "b"]


def test_unpin_returns_bool():
    b = ConversationPinBoard()
    b.pin("x", T1)
    assert b.unpin("x") is True
    assert b.unpin("x") is False
    assert not b.is_pinned("x")


def test_sort_key_pinned_first():
    b = ConversationPinBoard()
    b.pin("m", T2)
    assert b.sort_key("m", 99) == (0, 0)
    assert b.sort_key("z", 99) == (1, 99)


def test_blank_id_rejected():
    b = ConversationPinBoard()
    with pytest.raises(ValueError):
        b.pin("  ", T1)


def test_max_pins_validation():
    with pytest.raises(ValueError):
        ConversationPinBoard(max_pins=0)
