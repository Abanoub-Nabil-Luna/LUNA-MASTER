# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لملخص الكتابة النشطة."""
import pytest

from modules.core.loky_link_typing_summary import TypingSummary


def test_single_and_pair_text():
    t = TypingSummary()
    t.on_event("c1", "أحمد", 100)
    assert t.bubble_text("c1", 150) == "أحمد يكتب"
    t.on_event("c1", "سارة", 150)
    assert t.bubble_text("c1", 200) == "أحمد وسارة يكتبون"


def test_cap_with_others():
    t = TypingSummary(display_cap=1)
    for n in ("أحمد", "سارة", "منى"):
        t.on_event("c1", n, 100)
    assert t.bubble_text("c1", 150) == "أحمد و2 آخرون يكتبون"


def test_timeout_prunes():
    t = TypingSummary(timeout_ms=1_000)
    t.on_event("c1", "أحمد", 0)
    t.on_event("c1", "سارة", 900)
    assert t.active_names("c1", 1_200) == ["سارة"]
    assert t.bubble_text("c1", 5_000) is None


def test_rooms_are_independent():
    t = TypingSummary()
    t.on_event("c1", "أحمد", 0)
    t.on_event("c2", "سارة", 0)
    assert t.active_names("c1", 100) == ["أحمد"]
    assert t.active_names("c2", 100) == ["سارة"]
    assert t.active_rooms(100) == 2
    t.clear_room("c1")
    assert t.active_rooms(100) == 1


def test_repeated_event_moves_to_front():
    t = TypingSummary(display_cap=1)
    t.on_event("c", "أحمد", 0)
    t.on_event("c", "سارة", 10)
    t.on_event("c", "أحمد", 20)   # أحمد يعود للأحدث
    assert t.bubble_text("c", 30) == "أحمد و1 آخرون يكتبون"


def test_clear_room_returns_count():
    t = TypingSummary()
    t.on_event("c", "أ", 0)
    t.on_event("c", "ب", 0)
    assert t.clear_room("c") == 2
    assert t.clear_room("c") == 0


def test_validation():
    t = TypingSummary()
    with pytest.raises(ValueError):
        t.on_event(" ", "أحمد", 0)
    with pytest.raises(ValueError):
        t.on_event("c", "أحمد", -1)
    with pytest.raises(ValueError):
        TypingSummary(timeout_ms=0)
    with pytest.raises(ValueError):
        TypingSummary(display_cap=9)
