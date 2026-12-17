"""luna_epoch_convert — تحويل الإيبوك.

ثواني/أيام منذ العهد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from datetime import date, datetime, timezone

EPOCH = date(1970, 1, 1)


def to_epoch_days(value):
        "أيام منذ 1970-01-01."
        if isinstance(value, str):
                value = date.fromisoformat(value)
        if isinstance(value, datetime):
                value = value.date()
        return (value - EPOCH).days


def from_epoch_days(days):
        "تاريخ من أيام الإيبوك."
        days = int(days)
        return EPOCH + timedelta_compat(days)


def timedelta_compat(days):
        "غلاف timedelta."
        from datetime import timedelta
        return timedelta(days=days)


def to_epoch_seconds(value):
        "ثواني الإيبوك لمنتصف ليل تاريخ UTC."
        if isinstance(value, str):
                value = date.fromisoformat(value)
        moment = datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
        return int(moment.timestamp())


def epoch_breakdown(seconds):
        "يفكك ثواني إلى أيام/ساعات/دقائق/ثوانٍ."
        seconds = int(seconds)
        if seconds < 0:
                raise ValueError("negative seconds")
        days, rem = divmod(seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, secs = divmod(rem, 60)
        return {"days": days, "hours": hours, "minutes": minutes, "seconds": secs}


__all__ = [
        "EPOCH", "to_epoch_days", "from_epoch_days", "to_epoch_seconds",
        "epoch_breakdown", "timedelta_compat",
]
