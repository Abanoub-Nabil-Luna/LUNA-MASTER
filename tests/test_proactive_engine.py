from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "modules" / "learning"))

from proactive_engine import (  # noqa: E402
    ProactiveEngine,
    next_recurrence_time,
    parse_recurrence_schedule,
)


@pytest.fixture(scope="module")
def qt_app():
    app = QCoreApplication.instance()
    if app is None:
        app = QCoreApplication([])
    return app


@pytest.fixture
def engine(tmp_path, qt_app, monkeypatch):
    instance = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    notifications = []
    monkeypatch.setattr(
        instance,
        "send_notification",
        lambda title, message: notifications.append((title, message)),
    )
    yield instance, notifications
    instance.shutdown()


def _local(year, month, day, hour=12, minute=0):
    return datetime(year, month, day, hour, minute).astimezone()


def test_legacy_one_shot_reminder_still_fires_once(engine, monkeypatch):
    instance, notifications = engine
    now = _local(2026, 12, 5, 10, 0)
    monkeypatch.setattr(instance, "_now", lambda: now)
    instance.add_reminder("اجتماع", (now + timedelta(minutes=1)).isoformat())

    monkeypatch.setattr(instance, "_now", lambda: now + timedelta(minutes=2))
    instance.check_reminders()
    instance.check_reminders()

    assert notifications == [("تذكير من LOK", "اجتماع")]
    assert instance.list_reminders() == []
    assert instance.list_reminders(include_done=True)[0]["done"] is True


def test_interval_reminder_moves_forward_and_persists_run_count(engine, monkeypatch):
    instance, notifications = engine
    start = _local(2026, 12, 5, 10, 0)
    monkeypatch.setattr(instance, "_now", lambda: start)
    reminder_id = instance.add_recurring_reminder("اشرب ماء", "كل 30 دقيقة")

    row = instance.list_reminders()[0]
    assert row["id"] == reminder_id
    assert row["repeat"] == {"kind": "interval", "seconds": 1800}
    assert instance._normalize_datetime(row["date_time"]) == start + timedelta(minutes=30)

    fired_at = start + timedelta(minutes=31)
    monkeypatch.setattr(instance, "_now", lambda: fired_at)
    instance.check_reminders()

    row = instance.list_reminders()[0]
    assert row["done"] is False
    assert row["run_count"] == 1
    assert instance._normalize_datetime(row["date_time"]) == fired_at + timedelta(minutes=30)
    assert row["last_fired_at"] == fired_at.isoformat()
    assert notifications == [("تذكير من LOK", "اشرب ماء")]


def test_daily_schedule_uses_local_wall_clock_and_skips_missed_days():
    start = _local(2026, 12, 5, 22, 0)
    rule = parse_recurrence_schedule("كل يوم الساعة 9 صباحا")
    due = next_recurrence_time(rule, start)
    assert due == _local(2026, 12, 6, 9, 0)

    late = _local(2026, 12, 9, 10, 0)
    assert next_recurrence_time(rule, late) == _local(2026, 12, 10, 9, 0)


def test_weekly_schedule_requires_and_uses_explicit_weekday():
    rule = parse_recurrence_schedule("كل أسبوع يوم الاثنين الساعة 7:30 صباحا")
    start = _local(2026, 12, 6, 14, 0)  # Sunday
    assert next_recurrence_time(rule, start) == _local(2026, 12, 7, 7, 30)
    with pytest.raises(ValueError):
        parse_recurrence_schedule("كل أسبوع الساعة 9")


def test_weekdays_skip_saturday_and_sunday():
    rule = parse_recurrence_schedule("كل يوم عمل الساعة 8:00")
    friday_evening = _local(2026, 12, 4, 20, 0)
    assert next_recurrence_time(rule, friday_evening) == _local(2026, 12, 7, 8, 0)


def test_arabic_and_english_schedule_phrases_are_supported():
    assert parse_recurrence_schedule("daily at 09:15") == {
        "kind": "daily", "time": "09:15"
    }
    assert parse_recurrence_schedule("every 2 hours") == {
        "kind": "interval", "seconds": 7200
    }
    assert parse_recurrence_schedule("كل 45 دقيقة") == {
        "kind": "interval", "seconds": 2700
    }


@pytest.mark.parametrize("schedule", [
    "", "كل يوم", "كل أسبوع الساعة 9", "كل 10 ثواني",
    "كل 0 دقيقة", "كل 600000 دقيقة", "كل يوم الساعة 25:80",
])
def test_ambiguous_or_unsafe_recurrence_schedules_are_rejected(schedule):
    with pytest.raises(ValueError):
        parse_recurrence_schedule(schedule)


def test_repeating_reminder_survives_restart(tmp_path, qt_app, monkeypatch):
    path = tmp_path / "reminders.json"
    first = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    start = _local(2026, 12, 5, 10, 0)
    monkeypatch.setattr(first, "_now", lambda: start)
    first.add_recurring_reminder("راجع النسخة", "كل يوم الساعة 11:00")
    first.shutdown()

    second = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    try:
        row = second.list_reminders()[0]
        assert row["repeat"] == {"kind": "daily", "time": "11:00"}
        assert row["schedule_text"] == "كل يوم الساعة 11:00"
    finally:
        second.shutdown()


def test_legacy_group_three_title_when_rows_are_migrated(tmp_path, qt_app):
    path = tmp_path / "reminders.json"
    due = _local(2026, 12, 6, 9, 0)
    path.write_text(json.dumps([{
        "id": "legacy-1",
        "title": "مكالمة",
        "when": due.isoformat(),
        "status": "scheduled",
    }], ensure_ascii=False), encoding="utf-8")
    instance = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    try:
        row = instance.list_reminders()[0]
        assert row["message"] == "مكالمة"
        assert row["id"] == "legacy-1"
        assert row["done"] is False
    finally:
        instance.shutdown()


def test_default_reminder_storage_is_project_root(qt_app, monkeypatch):
    from proactive_engine import BASE_DIR, REMINDERS_PATH
    assert BASE_DIR == ROOT
    assert REMINDERS_PATH == ROOT / "reminders.json"


def test_recurring_commands_and_listing_are_wired_in_main():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "proactive.add_recurring_reminder(content, schedule)" in source
    assert "متكرر:" in source
    assert "يوميًا" in source or "يوميا" in source
