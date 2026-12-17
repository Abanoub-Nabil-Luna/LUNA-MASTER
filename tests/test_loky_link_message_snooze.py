# -*- coding: utf-8 -*-
"""اختبارات pytest النقية للوحة تأجيل الرسائل."""
import pytest
from datetime import datetime, timedelta, timezone

from modules.core.loky_link_message_snooze import MessageSnoozeBoard

NOW = datetime(2025, 5, 4, 20, 30, tzinfo=timezone.utc)


def test_soon_and_hour_presets():
    b = MessageSnoozeBoard()
    d1 = b.snooze("m1", "c1", "soon", NOW)
    assert d1 == NOW + timedelta(minutes=15)
    d2 = b.snooze("m2", "c1", "hour", NOW)
    assert d2 == NOW + timedelta(minutes=60)
    assert b.count() == 2


def test_tomorrow_uses_morning_hour():
    b = MessageSnoozeBoard(morning_hour=9)
    d = b.snooze("m3", "c2", "tomorrow", NOW)
    assert (d.year, d.month, d.day) == (2025, 5, 5)
    assert d.hour == 9 and d.minute == 0


def test_unknown_preset_rejected():
    b = MessageSnoozeBoard()
    with pytest.raises(ValueError):
        b.snooze("m", "c", "next_week", NOW)


def test_blank_ids_rejected():
    b = MessageSnoozeBoard()
    with pytest.raises(ValueError):
        b.snooze(" ", "c1", "soon", NOW)


def test_due_now_and_pop():
    b = MessageSnoozeBoard()
    b.snooze("a", "c1", "soon", NOW - timedelta(minutes=30))
    b.snooze("b", "c1", "hour", NOW + timedelta(minutes=10))
    due = b.due_now(NOW)
    assert [it.message_id for it in due] == ["a"]
    popped = b.pop_due(NOW)
    assert [it.message_id for it in popped] == ["a"]
    assert b.count() == 1
    assert not b.is_snoozed("a")
    assert b.is_snoozed("b")


def test_cancel_and_lookup():
    b = MessageSnoozeBoard()
    b.snooze("m", "c", "soon", NOW)
    assert b.cancel("m") is True
    assert b.cancel("m") is False
    assert b.due_at("m") is None


def test_naive_datetime_normalized():
    b = MessageSnoozeBoard()
    d = b.snooze("m", "c", "soon", NOW.replace(tzinfo=None))
    assert d.tzinfo is not None
    assert len(b.due_now(NOW.replace(tzinfo=None))) == 1
