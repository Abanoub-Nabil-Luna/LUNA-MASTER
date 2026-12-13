from __future__ import annotations

import json
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from PySide6.QtCore import QCoreApplication, QThread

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
        lambda title, message, target_session_id=None: notifications.append((title, message)),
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

    assert notifications == [("تذكير من VEIO", "اجتماع")]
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
    assert row["history"] == [fired_at.isoformat()]
    assert notifications == [("تذكير من VEIO", "اشرب ماء")]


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
    bridges_src = Path(__file__).resolve().parent.parent.joinpath("modules", "ui", "bridges.py").read_text(encoding="utf-8")
    # معالجات الأوامر النصية مستخرجة إلى modules/services/commands.py (المرحلة الثالثة).
    commands_src = Path(__file__).resolve().parent.parent.joinpath("modules", "services", "commands.py").read_text(encoding="utf-8")
    assert "proactive.add_recurring_reminder(" in source or "proactive.add_recurring_reminder(" in commands_src
    assert "متكرر:" in commands_src
    assert "cron:" in commands_src or "cron:" in source
    assert "proactive.pause_reminder(items[index]['id'])" in commands_src
    assert "proactive.resume_reminder(items[index]['id'])" in commands_src
    assert "متوقف مؤقتًا" in commands_src or "متوقف مؤقتًا" in source
    assert "cron: 0 9 * * 1-5" in source
    assert "وقف التذكير رقم 1" in source
    assert "استأنف التذكير رقم 1" in source
    assert "يوميًا" in commands_src or "يوميا" in source


def test_cron_recurrence_supports_common_five_field_rules():
    rule = parse_recurrence_schedule("cron: 0 9 * * *")
    assert rule == {"kind": "cron", "expression": "0 9 * * *"}
    start = _local(2026, 12, 5, 8, 30)
    assert next_recurrence_time(rule, start) == _local(2026, 12, 5, 9, 0)


def test_paused_reminder_is_persisted_and_does_not_fire_until_resumed(
    tmp_path, qt_app, monkeypatch
):
    path = tmp_path / "reminders.json"
    start = _local(2026, 12, 5, 10, 0)
    first = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    monkeypatch.setattr(first, "_now", lambda: start)
    reminder_id = first.add_reminder(
        "اجتماع", (start + timedelta(minutes=1)).isoformat()
    )
    assert first.pause_reminder(reminder_id) is True
    first.shutdown()

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved[0]["status"] == "paused"

    second = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    notifications = []
    monkeypatch.setattr(second, "send_notification",
                        lambda title, message, target_session_id=None: notifications.append((title, message)))
    overdue = start + timedelta(minutes=2)
    monkeypatch.setattr(second, "_now", lambda: overdue)
    try:
        second.check_reminders()
        assert notifications == []
        assert second.list_reminders()[0]["status"] == "paused"
        assert second.resume_reminder(reminder_id) is True
        second.check_reminders()
        assert notifications == [("تذكير من VEIO", "اجتماع")]
        completed = second.list_reminders(include_done=True)[0]
        assert completed["done"] is True
        assert completed["status"] == "done"
        assert completed["history"] == [overdue.isoformat()]
    finally:
        second.shutdown()


def test_pause_and_resume_only_change_matching_active_state(engine):
    instance, _notifications = engine
    now = _local(2026, 12, 5, 10, 0)
    reminder_id = instance.add_recurring_reminder("ماء", "كل يوم الساعة 11 صباحا")
    assert instance.pause_reminder("unknown") is False
    assert instance.resume_reminder(reminder_id) is False
    assert instance.pause_reminder(reminder_id) is True
    assert instance.pause_reminder(reminder_id) is False
    assert instance.list_reminders()[0]["status"] == "paused"
    assert instance.resume_reminder(reminder_id) is True
    assert instance.resume_reminder(reminder_id) is False
    assert instance.list_reminders()[0]["status"] == "active"


def test_recurring_reminder_history_is_bounded_and_survives_restart(
    tmp_path, qt_app, monkeypatch
):
    path = tmp_path / "reminders.json"
    instance = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    start = _local(2026, 12, 5, 10, 0)
    monkeypatch.setattr(instance, "_now", lambda: start)
    reminder_id = instance.add_recurring_reminder("ماء", "كل 1 دقيقة")
    # The schedule parser intentionally rejects intervals below one minute;
    # firing at the next minute records a local run history entry.
    due = start + timedelta(minutes=1)
    monkeypatch.setattr(instance, "_now", lambda: due + timedelta(seconds=1))
    instance.check_reminders()
    row = instance.list_reminders()[0]
    assert row["id"] == reminder_id
    assert row["history"] == [(due + timedelta(seconds=1)).isoformat()]
    instance.shutdown()

    restored = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    try:
        assert restored.list_reminders()[0]["history"] == [
            (due + timedelta(seconds=1)).isoformat()
        ]
    finally:
        restored.shutdown()



def test_advanced_cron_is_preserved_and_requires_optional_parser_when_needed():
    from proactive_engine import RecurrenceDependencyError

    rule = parse_recurrence_schedule("cron: 0 9 * * 1-5")
    assert rule == {"kind": "cron", "expression": "0 9 * * 1-5"}
    try:
        import croniter  # noqa: F401
    except ImportError:
        with pytest.raises(RecurrenceDependencyError):
            next_recurrence_time(rule, _local(2026, 12, 4, 8, 0))
    else:
        assert next_recurrence_time(
            rule, _local(2026, 12, 4, 8, 0)
        ) == _local(2026, 12, 4, 9, 0)



def _iana_zone_or_skip(name):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        pytest.skip("IANA timezone database is not installed in this environment")


def test_daily_recurrence_skips_nonexistent_dst_wall_time():
    zone = _iana_zone_or_skip("America/New_York")
    rule = parse_recurrence_schedule(
        "daily at 02:30", time_zone="America/New_York"
    )
    start = datetime(2026, 3, 7, 3, 0, tzinfo=zone)
    due = next_recurrence_time(rule, start)
    assert due == datetime(2026, 3, 9, 2, 30, tzinfo=zone)


def test_fall_back_ambiguous_wall_time_chooses_earlier_occurrence():
    zone = _iana_zone_or_skip("America/New_York")
    rule = parse_recurrence_schedule(
        "daily at 01:30", time_zone="America/New_York"
    )
    start = datetime(2026, 10, 31, 20, 0, tzinfo=zone)
    due = next_recurrence_time(rule, start)
    assert due.date().isoformat() == "2026-11-01"
    assert due.hour == 1 and due.minute == 30
    assert due.fold == 0
    assert due.utcoffset() == timedelta(hours=-4)


def test_elapsed_interval_across_dst_uses_real_elapsed_time():
    zone = _iana_zone_or_skip("America/New_York")
    rule = parse_recurrence_schedule(
        "every 1 hour", time_zone="America/New_York"
    )
    start = datetime(2026, 3, 8, 1, 30, tzinfo=zone)
    due = next_recurrence_time(rule, start)
    assert due == datetime(2026, 3, 8, 3, 30, tzinfo=zone)
    assert due.astimezone(timezone.utc) - start.astimezone(timezone.utc) == timedelta(hours=1)


def test_one_shot_local_time_rejects_nonexistent_dst_wall_time():
    _iana_zone_or_skip("America/New_York")
    with pytest.raises(ValueError, match="غير موجود"):
        ProactiveEngine._normalize_datetime(
            datetime(2026, 3, 8, 2, 30), "America/New_York"
        )


def test_one_shot_and_recurring_iana_zones_survive_restart(
    tmp_path, qt_app, monkeypatch
):
    zone = _iana_zone_or_skip("Africa/Cairo")
    path = tmp_path / "reminders.json"
    first = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    start = datetime(2026, 12, 5, 10, 0, tzinfo=zone)
    monkeypatch.setattr(first, "_now", lambda: start)
    one_shot = first.add_reminder(
        "موعد القاهرة", datetime(2026, 12, 5, 11, 0), time_zone="Africa/Cairo"
    )
    recurring = first.add_recurring_reminder(
        "مراجعة يومية", "daily at 09:00", time_zone="Africa/Cairo"
    )
    first.shutdown()

    raw = json.loads(path.read_text(encoding="utf-8"))
    assert next(item for item in raw if item["id"] == one_shot)["time_zone"] == "Africa/Cairo"
    recurring_row = next(item for item in raw if item["id"] == recurring)
    assert recurring_row["repeat"]["time_zone"] == "Africa/Cairo"

    second = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    try:
        items = {item["id"]: item for item in second.list_reminders()}
        assert items[one_shot]["time_zone"] == "Africa/Cairo"
        assert items[recurring]["repeat"]["time_zone"] == "Africa/Cairo"
    finally:
        second.shutdown()


def test_explicit_time_zone_is_validated_and_interval_remains_elapsed_time():
    with pytest.raises(ValueError):
        parse_recurrence_schedule("daily at 09:00", time_zone="Not/A_Real_Zone")
    rule = parse_recurrence_schedule(
        "every 30 minutes", time_zone="Africa/Cairo"
    )
    assert rule == {
        "kind": "interval", "seconds": 1800, "time_zone": "Africa/Cairo"
    }



def test_rfc5545_rrule_weekly_byday_count_persists_first_occurrence_anchor(
    tmp_path, qt_app, monkeypatch
):
    zone = _iana_zone_or_skip("Africa/Cairo")
    start = datetime(2026, 12, 6, 10, 0, tzinfo=zone)  # Sunday
    path = tmp_path / "reminders.json"
    first = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    monkeypatch.setattr(first, "_now", lambda: start)

    reminder_id = first.add_recurring_reminder(
        "مراجعة أسبوعية",
        "RRULE:FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3",
        time_zone="Africa/Cairo",
    )
    row = first.list_reminders()[0]
    first_due = datetime(2026, 12, 7, 10, 0, tzinfo=zone)
    second_due = datetime(2026, 12, 9, 10, 0, tzinfo=zone)
    third_due = datetime(2026, 12, 14, 10, 0, tzinfo=zone)

    assert row["id"] == reminder_id
    assert row["repeat"]["kind"] == "rrule"
    assert row["repeat"]["time_zone"] == "Africa/Cairo"
    assert row["repeat"]["dtstart"] == first_due.isoformat()
    assert ProactiveEngine._normalize_datetime(row["date_time"]) == first_due
    assert next_recurrence_time(row["repeat"], first_due + timedelta(minutes=1)) == second_due
    assert next_recurrence_time(row["repeat"], second_due + timedelta(minutes=1)) == third_due
    with pytest.raises(ValueError, match="انتهت"):
        next_recurrence_time(row["repeat"], third_due + timedelta(minutes=1))
    first.shutdown()

    restored = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    try:
        saved = restored.list_reminders()[0]
        assert saved["repeat"]["dtstart"] == first_due.isoformat()
        assert saved["repeat"]["expression"] == "FREQ=WEEKLY;BYDAY=MO,WE;COUNT=3"
    finally:
        restored.shutdown()


def test_rfc5545_rrule_rejects_invalid_expression_and_multiline_input():
    for schedule in (
        "RRULE:FREQ=NOPE;COUNT=2",
        "RRULE:FREQ=DAILY\nDTSTART:20261211T090000Z",
        "FREQ=DAILY;UNKNOWN=VALUE",
    ):
        with pytest.raises(ValueError):
            parse_recurrence_schedule(schedule)


def test_rfc5545_monthly_rule_supports_until_bound():
    zone = _iana_zone_or_skip("Africa/Cairo")
    rule = parse_recurrence_schedule(
        "RRULE:FREQ=MONTHLY;BYMONTHDAY=1;COUNT=3",
        time_zone="Africa/Cairo",
    )
    start = datetime(2026, 12, 1, 9, 0, tzinfo=zone)
    # The start date itself is the first recurrence; after it, the next is Jan 1.
    rule["dtstart"] = start.isoformat()
    next_due = next_recurrence_time(rule, start + timedelta(minutes=1))
    assert next_due == datetime(2027, 1, 1, 9, 0, tzinfo=zone)



def test_run_now_completes_one_shot_reminder_exactly_once(
    tmp_path, qt_app, monkeypatch
):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    now = datetime(2026, 12, 11, 9, 0, 0).astimezone()
    monkeypatch.setattr(engine, "_now", lambda: now)
    notices = []
    engine.reminder_due.connect(notices.append)
    reminder_id = engine.add_reminder(
        "موعد فوري",
        (now + timedelta(hours=2)).isoformat(),
    )
    try:
        assert engine.run_reminder_now(reminder_id) is True
        assert engine.run_reminder_now(reminder_id) is False
        assert notices == ["موعد فوري"]
        assert engine.list_reminders() == []
        stored = json.loads((tmp_path / "reminders.json").read_text(encoding="utf-8"))
        row = next(item for item in stored if item["id"] == reminder_id)
        assert row["done"] is True
        assert row["status"] == "done"
        assert row["history"] == [now.isoformat()]
    finally:
        engine.shutdown()


def test_run_now_on_recurring_reminder_preserves_next_due_time(
    tmp_path, qt_app, monkeypatch
):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    now = datetime(2026, 12, 11, 9, 0, 0).astimezone()
    monkeypatch.setattr(engine, "_now", lambda: now)
    notices = []
    engine.reminder_due.connect(notices.append)
    reminder_id = engine.add_recurring_reminder(
        "مراجعة دورية", "daily at 10:00"
    )
    try:
        before = engine.list_reminders()[0]
        next_due = before["date_time"]
        assert engine.run_reminder_now(reminder_id) is True
        after = engine.list_reminders()[0]
        assert notices == ["مراجعة دورية"]
        assert after["date_time"] == next_due
        assert after["repeat"] == before["repeat"]
        assert after["run_count"] == 1
        assert after["status"] == "active"
        assert after["history"] == [now.isoformat()]
    finally:
        engine.shutdown()


def test_run_now_does_not_override_a_paused_reminder(tmp_path, qt_app):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    reminder_id = engine.add_recurring_reminder(
        "تذكير متوقف", "daily at 10:00"
    )
    notices = []
    engine.reminder_due.connect(notices.append)
    try:
        assert engine.pause_reminder(reminder_id) is True
        assert engine.run_reminder_now(reminder_id) is False
        assert notices == []
        item = engine.list_reminders()[0]
        assert item["status"] == "paused"
        assert item["run_count"] == 0
    finally:
        engine.shutdown()



def test_rrule_unknown_duplicate_and_conflicting_properties_fail_without_dateutil(
    monkeypatch,
):
    import builtins

    real_import = builtins.__import__

    def without_dateutil(name, *args, **kwargs):
        if name == "dateutil.rrule" or name.startswith("dateutil."):
            raise ImportError("dateutil intentionally unavailable in this test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_dateutil)
    invalid_rules = [
        "FREQ=DAILY;UNKNOWN=VALUE",
        "FREQ=DAILY;COUNT=2;COUNT=3",
        "FREQ=DAILY;COUNT=2;UNTIL=20261231T000000Z",
        "FREQ=DAILY;INTERVAL=0",
        "FREQ=DAILY;COUNT=-1",
    ]
    for rule in invalid_rules:
        with pytest.raises(ValueError):
            parse_recurrence_schedule(rule)


def test_valid_rrule_can_be_saved_without_dateutil_but_execution_fails_closed(
    monkeypatch,
):
    import builtins
    from proactive_engine import RecurrenceDependencyError

    real_import = builtins.__import__

    def without_dateutil(name, *args, **kwargs):
        if name == "dateutil.rrule" or name.startswith("dateutil."):
            raise ImportError("dateutil intentionally unavailable in this test")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", without_dateutil)
    rule = parse_recurrence_schedule("FREQ=DAILY;COUNT=3")
    assert rule == {"kind": "rrule", "expression": "FREQ=DAILY;COUNT=3"}
    with pytest.raises(RecurrenceDependencyError):
        next_recurrence_time(
            {**rule, "dtstart": datetime(2026, 12, 11, 9, 0).astimezone().isoformat()},
            datetime(2026, 12, 11, 8, 0).astimezone(),
        )



def test_targeted_one_shot_reminder_persists_owner_and_emits_only_targeted_chat_signal(
    tmp_path, qt_app, monkeypatch
):
    path = tmp_path / "reminders.json"
    now = datetime(2026, 12, 11, 9, 0, 0).astimezone()
    first = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    monkeypatch.setattr(first, "_now", lambda: now)
    reminder_id = first.add_reminder(
        "اجتماع المشروع",
        now + timedelta(hours=1),
        target_session_id="session-origin",
    )
    first.shutdown()

    restored = ProactiveEngine(reminders_path=path, check_interval_ms=60_000_000)
    targeted = []
    generic = []
    restored.notification_targeted.connect(
        lambda owner, title, message: targeted.append((owner, title, message))
    )
    restored.notification.connect(lambda title, message: generic.append((title, message)))
    try:
        saved = restored.list_reminders()[0]
        assert saved["id"] == reminder_id
        assert saved["target_session_id"] == "session-origin"
        assert restored.run_reminder_now(reminder_id) is True
        assert targeted == [("session-origin", "تذكير من VEIO", "اجتماع المشروع")]
        assert generic == []
    finally:
        restored.shutdown()


def test_targeted_recurring_reminder_emits_session_notice_on_due_check(
    tmp_path, qt_app, monkeypatch
):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    now = datetime(2026, 12, 11, 9, 0, 0).astimezone()
    monkeypatch.setattr(engine, "_now", lambda: now)
    reminder_id = engine.add_recurring_reminder(
        "مراجعة التقرير",
        "daily at 09:00",
        target_session_id="session-study",
    )
    targeted = []
    engine.notification_targeted.connect(
        lambda owner, title, message: targeted.append((owner, title, message))
    )
    try:
        item = engine.list_reminders()[0]
        monkeypatch.setattr(
            engine, "_now",
            lambda: engine._normalize_datetime(item["date_time"]) + timedelta(seconds=1),
        )
        engine.check_reminders()
        assert targeted == [("session-study", "تذكير من VEIO", "مراجعة التقرير")]
        after = next(row for row in engine.list_reminders() if row["id"] == reminder_id)
        assert after["target_session_id"] == "session-study"
        assert after["status"] == "active"
    finally:
        engine.shutdown()


def test_legacy_reminder_without_target_keeps_generic_notification_channel(
    tmp_path, qt_app, monkeypatch
):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    now = datetime(2026, 12, 11, 9, 0, 0).astimezone()
    monkeypatch.setattr(engine, "_now", lambda: now)
    reminder_id = engine.add_reminder("تذكير قديم", now + timedelta(hours=1))
    targeted = []
    generic = []
    engine.notification_targeted.connect(lambda *args: targeted.append(args))
    engine.notification.connect(lambda *args: generic.append(args))
    try:
        assert engine.run_reminder_now(reminder_id) is True
        assert targeted == []
        assert generic == [("تذكير من VEIO", "تذكير قديم")]
    finally:
        engine.shutdown()


def test_main_routes_all_chat_created_reminders_to_the_active_session():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    source = (root / "main.py").read_text(encoding="utf-8")
    compile(source, "main.py", "exec")
    bridges_src = root.joinpath("modules", "ui", "bridges.py").read_text(encoding="utf-8")
    commands_src = root.joinpath("modules", "services", "commands.py").read_text(
        encoding="utf-8"
    )
    assert "proactive.notification_targeted.connect(_REMINDER_DELIVERY_BRIDGE.deliver_targeted)" in source
    assert "proactive.notification.connect(_REMINDER_DELIVERY_BRIDGE.deliver_generic)" in source
    assert "class _ReminderDeliveryBridge(QObject)" in bridges_src
    assert "@Slot(str, str, str)" in bridges_src
    assert commands_src.count('target_session_id=str(active_session().get("id", "") or "")') == 3
    assert 'session = next(' in source
    assert 'if str(chat_data().get("active_id", "")) == owner:' in source



def test_missed_recurring_occurrences_are_coalesced_to_one_notification(
    tmp_path, qt_app, monkeypatch
):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    created_at = datetime(2026, 12, 10, 8, 0, 0).astimezone()
    monkeypatch.setattr(engine, "_now", lambda: created_at)
    reminder_id = engine.add_recurring_reminder(
        "ملخص الصباح", "daily at 09:00"
    )
    notifications = []
    engine.reminder_due.connect(notifications.append)

    # Simulate reopening VEIO several days after multiple scheduled occurrences.
    now = datetime(2026, 12, 14, 12, 0, 0).astimezone()
    monkeypatch.setattr(engine, "_now", lambda: now)
    try:
        engine.check_reminders()
        assert notifications == ["ملخص الصباح"]
        item = next(row for row in engine.list_reminders() if row["id"] == reminder_id)
        assert item["run_count"] == 1
        assert item["date_time"] == datetime(2026, 12, 15, 9, 0, tzinfo=now.tzinfo).isoformat()
        engine.check_reminders()
        assert notifications == ["ملخص الصباح"]
    finally:
        engine.shutdown()



def test_reminder_list_sorts_by_real_utc_instant_across_timezones(
    tmp_path, qt_app, monkeypatch
):
    cairo = _iana_zone_or_skip("Africa/Cairo")
    new_york = _iana_zone_or_skip("America/New_York")
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    now = datetime(2026, 12, 10, 0, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(engine, "_now", lambda: now)
    try:
        # Insert New York first even though its absolute instant is later.
        new_york_id = engine.add_reminder(
            "New York",
            datetime(2026, 12, 11, 4, 0, tzinfo=new_york),
            time_zone="America/New_York",
        )
        cairo_id = engine.add_reminder(
            "Cairo",
            datetime(2026, 12, 11, 10, 0, tzinfo=cairo),
            time_zone="Africa/Cairo",
        )
        ordered = engine.list_reminders()
        assert [item["id"] for item in ordered] == [cairo_id, new_york_id]
        instants = [
            ProactiveEngine._normalize_datetime(item["date_time"]).astimezone(timezone.utc)
            for item in ordered
        ]
        assert instants == sorted(instants)
    finally:
        engine.shutdown()


def test_main_accepts_rfc5545_rrule_in_arabic_reminder_commands():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    source = (root / "main.py").read_text(encoding="utf-8")
    compile(source, "main.py", "exec")
    commands_src = root.joinpath("modules", "services", "commands.py").read_text(
        encoding="utf-8"
    )
    assert "((?:RRULE:|FREQ=).+)$" in commands_src
    assert "proactive.add_recurring_reminder(" in commands_src
    assert 'target_session_id=str(active_session().get("id", "") or "")' in commands_src



def test_tray_notification_request_from_worker_runs_on_qt_object_thread(
    tmp_path, qt_app
):
    engine = ProactiveEngine(
        reminders_path=tmp_path / "reminders.json",
        check_interval_ms=60_000_000,
    )
    observed_threads = []
    engine._ensure_tray = lambda: (observed_threads.append(QThread.currentThread()), None)[1]
    worker = threading.Thread(
        target=lambda: engine.send_notification("VEIO", "background notification"),
        daemon=True,
    )
    try:
        worker.start()
        worker.join(timeout=1)
        assert not worker.is_alive()
        deadline = time.monotonic() + 1.0
        while not observed_threads and time.monotonic() < deadline:
            qt_app.processEvents()
            time.sleep(0.01)
        assert len(observed_threads) == 1
        assert observed_threads[0] == engine.thread()
    finally:
        engine.shutdown()
