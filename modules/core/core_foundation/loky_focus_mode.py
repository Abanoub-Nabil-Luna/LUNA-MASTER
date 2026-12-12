"""Local VEIO focus sessions with automatic expiry and notification policy.

This module does not change Windows Do Not Disturb / Focus Assist settings.
Those OS controls remain user-owned and are opened through Windows Settings.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from math import ceil
from typing import Any


DEFAULT_DURATION_MINUTES = 25
MIN_DURATION_MINUTES = 1
MAX_DURATION_MINUTES = 480


def _local_now(now: datetime | None = None) -> datetime:
    value = now or datetime.now().astimezone()
    return value.astimezone() if value.tzinfo is None else value


def settings(state: dict[str, Any]) -> dict[str, Any]:
    cfg = state.setdefault("focus_mode", {})
    cfg.setdefault("enabled", False)
    cfg.setdefault("started_at", "")
    cfg.setdefault("ends_at", "")
    cfg.setdefault("duration_minutes", DEFAULT_DURATION_MINUTES)
    cfg.setdefault("allow_reminders", False)
    cfg.setdefault("ended_at", "")
    return cfg


def _end_time(cfg: dict[str, Any]) -> datetime | None:
    raw = str(cfg.get("ends_at") or "").strip()
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None
    return value.astimezone() if value.tzinfo is None else value


def is_active(state: dict[str, Any], now: datetime | None = None) -> bool:
    """Return whether a focus session is currently active; expired/corrupt sessions fail inactive."""
    cfg = settings(state)
    if not bool(cfg.get("enabled")):
        return False
    ends_at = _end_time(cfg)
    if ends_at is None:
        return False
    moment = _local_now(now)
    if ends_at.tzinfo is not None and moment.tzinfo is None:
        moment = moment.replace(tzinfo=ends_at.tzinfo)
    return moment < ends_at


def start(
    state: dict[str, Any],
    duration_minutes: int = DEFAULT_DURATION_MINUTES,
    *,
    allow_reminders: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Start/replace a bounded focus session. Does not alter notification preferences."""
    if isinstance(duration_minutes, bool):
        raise ValueError("مدة التركيز يجب أن تكون رقمًا صحيحًا بالدقائق.")
    try:
        minutes = int(duration_minutes)
    except (TypeError, ValueError):
        raise ValueError("مدة التركيز يجب أن تكون رقمًا صحيحًا بالدقائق.") from None
    if not MIN_DURATION_MINUTES <= minutes <= MAX_DURATION_MINUTES:
        raise ValueError(f"مدة التركيز يجب أن تكون بين {MIN_DURATION_MINUTES} و{MAX_DURATION_MINUTES} دقيقة.")

    started = _local_now(now)
    ends = started + timedelta(minutes=minutes)
    cfg = settings(state)
    cfg.update({
        "enabled": True,
        "started_at": started.isoformat(timespec="seconds"),
        "ends_at": ends.isoformat(timespec="seconds"),
        "duration_minutes": minutes,
        "allow_reminders": bool(allow_reminders),
        "ended_at": "",
    })
    return status(state, started)


def stop(state: dict[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
    """End the current focus session without changing notification category preferences."""
    moment = _local_now(now)
    cfg = settings(state)
    was_active = is_active(state, moment)
    cfg["enabled"] = False
    cfg["ended_at"] = moment.isoformat(timespec="seconds")
    return {"active": False, "was_active": was_active, "allow_reminders": bool(cfg.get("allow_reminders"))}


def status(state: dict[str, Any], now: datetime | None = None) -> dict[str, Any]:
    cfg = settings(state)
    active = is_active(state, now)
    remaining = 0
    ends_at = _end_time(cfg)
    if active and ends_at is not None:
        delta = ends_at - _local_now(now)
        remaining = max(0, ceil(delta.total_seconds() / 60))
    return {
        "active": active,
        "started_at": str(cfg.get("started_at") or ""),
        "ends_at": str(cfg.get("ends_at") or ""),
        "duration_minutes": int(cfg.get("duration_minutes") or DEFAULT_DURATION_MINUTES),
        "remaining_minutes": remaining,
        "allow_reminders": bool(cfg.get("allow_reminders", False)),
    }


def describe(state: dict[str, Any], now: datetime | None = None) -> str:
    current = status(state, now)
    if not current["active"]:
        return "وضع التركيز متوقف."
    reminder_text = "التذكيرات مسموحة" if current["allow_reminders"] else "كل إشعارات VEIO مكتومة، بما فيها التذكيرات"
    return (
        f"وضع التركيز نشط — متبقٍ نحو {current['remaining_minutes']} دقيقة. "
        f"{reminder_text}. ينتهي في {current['ends_at']}."
    )
