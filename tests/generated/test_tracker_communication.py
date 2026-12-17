"""Tests for modules.generated.communication.communication_tracker ( Review before wiring into runtime)."""

from datetime import date, timedelta

import pytest

from modules.generated.communication.tracker_communication import Entry, TrackerState


def test_add_and_daily_total():
    t = TrackerState()
    day = date(2025, 1, 10)
    t.add(day, 2)
    t.add(day, 1.5, "ملاحظة")
    assert t.daily_total(day) == 3.5
    assert t.daily_total(day + timedelta(days=1)) == 0


def test_negative_amount_rejected():
    t = TrackerState()
    with pytest.raises(ValueError):
        t.add(date(2025, 1, 10), -1)


def test_streak_counts_backwards_from_today_or_yesterday():
    t = TrackerState()
    today = date(2025, 1, 10)
    t.add(today, 1)
    t.add(today - timedelta(days=1), 1)
    t.add(today - timedelta(days=2), 1)
    assert t.streak(today) == 3


def test_streak_survives_missing_today():
    t = TrackerState()
    today = date(2025, 1, 10)
    t.add(today - timedelta(days=1), 2)
    t.add(today - timedelta(days=2), 2)
    assert t.streak(today) == 2
    assert t.streak(today - timedelta(days=1)) == 2


def test_streak_zero_when_empty():
    assert TrackerState().streak(date(2025, 1, 10)) == 0


def test_summary_mentions_today_and_streak():
    t = TrackerState()
    today = date(2025, 1, 10)
    t.add(today, 3)
    text = t.summary(today)
    assert "3" in text and "1 يوم" in text


def test_last_n_days_returns_requested_window():
    t = TrackerState()
    today = date(2025, 1, 10)
    t.add(today - timedelta(days=3), 4)
    window = t.last_n_days(today, 7)
    assert len(window) == 7
    assert sum(1 for v in window.values() if v == 4) == 1


def test_entry_frozen():
    e = Entry(day=date(2025, 1, 1), amount=1)
    with pytest.raises(Exception):
        e.amount = 5
