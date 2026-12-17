"""luna_epoch_convert — تحويلات الأزمنة بين الطوابع والصيغ.

ثواني/مللي ثانية، ISO، واتجاهان مع مناطق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _datetime


def to_epoch(dt):
    "طابع زمني بالثواني من تاريخ/نص."
    value = _coerce(dt)
    return int(value.replace(tzinfo=_datetime.timezone.utc).timestamp())


def to_epoch_ms(dt):
    "طابع زمني بالمللي ثانية."
    return to_epoch(dt) * 1000


def _coerce(value):
    if isinstance(value, _datetime.datetime):
        return value
    if isinstance(value, _datetime.date):
        return _datetime.datetime(value.year, value.month, value.day)
    text = str(value or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return _datetime.datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError("unrecognized datetime: " + text)


def from_epoch(seconds):
    "تاريخ UTC من طابع ثوانٍ."
    seconds = _number(seconds)
    return _datetime.datetime.fromtimestamp(seconds, tz=_datetime.timezone.utc)


def from_epoch_ms(ms):
    "تاريخ UTC من طابع مللي ثانية."
    return from_epoch(_number(ms) / 1000.0)


def _number(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        raise ValueError("not a number: " + str(value))


def iso_from_epoch(seconds, with_tz=True):
    "نص ISO من طابع."
    dt = from_epoch(seconds)
    text = dt.isoformat()
    return text if with_tz else text.replace("+00:00", "")


def epoch_from_iso(text):
    "طابع من نص ISO."
    cleaned = str(text or "").strip().replace("Z", "+00:00")
    try:
        dt = _datetime.datetime.fromisoformat(cleaned)
    except ValueError:
        raise ValueError("invalid ISO datetime: " + text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_datetime.timezone.utc)
    return int(dt.timestamp())


def today_epoch():
    "طابع منتصف ليلة اليوم UTC."
    now = _datetime.datetime.now(tz=_datetime.timezone.utc)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return int(midnight.timestamp())


def relative_time(seconds, now=None):
    "وصف نسبي عربي لفارق طوابع."
    seconds = _number(seconds)
    if now is None:
        now = int(_datetime.datetime.now(tz=_datetime.timezone.utc).timestamp())
    delta = seconds - now
    abs_delta = abs(delta)
    if abs_delta < 60:
        return "الآن"
    minutes = abs_delta // 60
    if minutes < 60:
        text = str(minutes) + " دقيقة"
    elif minutes < 1440:
        hours = minutes // 60
        text = str(hours) + " ساعة"
    elif minutes < 43200:
        days = minutes // 1440
        text = str(days) + " يوم"
    else:
        months = minutes // 43200
        text = str(months) + " شهر"
    return "بعد " + text if delta > 0 else "منذ " + text


def age_of_epoch(seconds, now=None):
    "عمر طابع بالأيام."
    if now is None:
        now = int(_datetime.datetime.now(tz=_datetime.timezone.utc).timestamp())
    return max(0, (_number(now) - _number(seconds)) // 86400)


def is_same_day(a, b):
    "هل طابعان في نفس يوم UTC؟"
    return from_epoch(a).date() == from_epoch(b).date()


def human_readable(seconds):
    "صيغة مقروءة YYYY-MM-DD HH:MM UTC."
    return from_epoch(seconds).strftime("%Y-%m-%d %H:%M UTC")


__all__ = [
    "to_epoch", "to_epoch_ms", "from_epoch", "from_epoch_ms",
    "iso_from_epoch", "epoch_from_iso", "today_epoch", "relative_time",
    "age_of_epoch", "is_same_day", "human_readable",
]
