# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لفهرس سجل المكالمات."""
import pytest
from datetime import date, datetime, timedelta, timezone

from modules.core.loky_link_call_log import CallLogIndex

NOW = datetime(2025, 9, 15, 18, 0, tzinfo=timezone.utc)


def test_add_and_rules():
    idx = CallLogIndex()
    assert idx.add("c1", "outgoing", 300, NOW) is True
    assert idx.add("c2", "missed", 0, NOW) is True
    assert idx.add("c3", "missed", 120, NOW) is False
    assert idx.count() == 2


def test_unknown_kind_rejected():
    idx = CallLogIndex()
    with pytest.raises(ValueError):
        idx.add("c1", "telepathy", 60, NOW)
    with pytest.raises(ValueError):
        idx.add("c1", "outgoing", -1, NOW)


def test_by_day_filters_and_sorts():
    idx = CallLogIndex()
    d1 = NOW - timedelta(days=1)
    idx.add("c1", "incoming", 60, d1 + timedelta(hours=20))
    idx.add("c1", "outgoing", 60, d1 + timedelta(hours=10))
    idx.add("c2", "outgoing", 60, NOW)
    day_entries = idx.by_day(d1.date())
    assert len(day_entries) == 2
    assert day_entries[0].at < day_entries[1].at


def test_totals_and_minutes():
    idx = CallLogIndex()
    idx.add("c1", "incoming", 120, NOW)
    idx.add("c1", "outgoing", 180, NOW)
    idx.add("c2", "missed", 0, NOW)
    t = idx.totals()
    assert t == {"incoming": 1, "outgoing": 1, "missed": 1}
    assert idx.minutes_total() == 5


def test_missed_streak_and_callback():
    idx = CallLogIndex()
    for i in range(3):
        idx.add("cx", "missed", 0, NOW - timedelta(minutes=30 - i))
    idx.add("cx", "outgoing", 60, NOW - timedelta(hours=2))
    assert idx.missed_streak("cx", NOW) == 3
    assert idx.should_suggest_callback("cx", NOW) is True
    assert idx.should_suggest_callback("cx", NOW, threshold=5) is False


def test_streak_broken_by_answered():
    idx = CallLogIndex()
    idx.add("cy", "missed", 0, NOW - timedelta(minutes=10))
    idx.add("cy", "incoming", 60, NOW - timedelta(minutes=5))
    idx.add("cy", "missed", 0, NOW - timedelta(minutes=1))
    assert idx.missed_streak("cy", NOW) == 1


def test_summary_and_clear():
    idx = CallLogIndex()
    idx.add("c1", "incoming", 600, NOW)
    idx.add("c2", "missed", 0, NOW)
    s = idx.summary_line()
    assert "2 مكالمات" in s and "فائتة: 1" in s and "10 دقيقة" in s
    assert idx.clear() == 2
    assert idx.count() == 0
