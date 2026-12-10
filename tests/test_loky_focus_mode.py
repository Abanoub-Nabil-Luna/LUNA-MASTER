from __future__ import annotations

from datetime import datetime, timedelta, timezone

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "modules" / "core"))

import loky_focus_mode as FOCUS  # noqa: E402
import loky_notify as NOTIFY  # noqa: E402


def test_focus_session_starts_with_bounded_end_and_reminder_policy():
    state = {}
    now = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)

    session = FOCUS.start(state, 50, allow_reminders=True, now=now)

    assert session["active"] is True
    assert session["remaining_minutes"] == 50
    assert session["allow_reminders"] is True
    assert state["focus_mode"]["ends_at"] == "2026-12-10T10:50:00+00:00"


def test_focus_session_expires_automatically_without_mutating_notification_preferences():
    state = {"notifications": {"enabled": True, "categories": {"reminder": True}}}
    now = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)
    FOCUS.start(state, 25, now=now)

    assert FOCUS.is_active(state, now + timedelta(minutes=24, seconds=59))
    assert not FOCUS.is_active(state, now + timedelta(minutes=25))
    assert state["notifications"]["enabled"] is True
    assert state["notifications"]["categories"]["reminder"] is True


def test_focus_session_stops_explicitly_and_can_restart():
    state = {}
    now = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)
    FOCUS.start(state, 25, now=now)

    stopped = FOCUS.stop(state, now=now + timedelta(minutes=5))

    assert stopped["was_active"] is True
    assert not FOCUS.is_active(state, now + timedelta(minutes=6))
    assert FOCUS.start(state, 10, now=now + timedelta(minutes=6))["active"] is True


@pytest.mark.parametrize("duration", [0, -1, 481, "not-a-number", True])
def test_focus_duration_rejects_invalid_values(duration):
    with pytest.raises(ValueError):
        FOCUS.start({}, duration)


def test_corrupt_or_missing_expiry_fails_inactive():
    assert not FOCUS.is_active({"focus_mode": {"enabled": True, "ends_at": "not-a-date"}})
    assert not FOCUS.is_active({"focus_mode": {"enabled": True}})

def test_focus_mode_mutes_veio_notifications_but_can_allow_user_reminders():
    state = {}
    now = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)
    FOCUS.start(state, 25, now=now)

    assert not NOTIFY.should_notify("reply", state, now)
    assert not NOTIFY.should_notify("reminder", state, now)

    FOCUS.start(state, 25, allow_reminders=True, now=now)
    assert not NOTIFY.should_notify("reply", state, now)
    assert NOTIFY.should_notify("reminder", state, now)


def test_expired_focus_does_not_keep_notifications_muted():
    state = {}
    now = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)
    FOCUS.start(state, 1, now=now)

    assert NOTIFY.should_notify("reply", state, now + timedelta(minutes=1))
