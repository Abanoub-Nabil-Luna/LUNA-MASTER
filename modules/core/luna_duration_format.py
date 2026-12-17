"""luna_duration_format — تنسيق المدد الزمنية بالعربية والإنجليزية.

من ثوانٍ إلى (أيام، ساعات، دقائق، ثوانٍ) وتنسيق مقروء وتحليل معاكس.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_UNITS_AR = [(86400, "يوم"), (3600, "ساعة"), (60, "دقيقة"), (1, "ثانية")]
_UNITS_EN = [(86400, "d"), (3600, "h"), (60, "m"), (1, "s")]
_PARSE_UNITS = {"d": 86400, "day": 86400, "h": 3600, "hr": 3600, "m": 60, "min": 60, "s": 1, "sec": 1}


def breakdown(total_seconds):
    "يفكك مدة إلى (أيام، ساعات، دقائق، ثوانٍ)."
    total = int(total_seconds)
    if total < 0:
        raise ValueError("duration must be non-negative")
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    return days, hours, minutes, seconds


def format_ar(total_seconds, skip_zero=True):
    "تنسيق عربي مثل: 2 يوم و 3 ساعة و 5 دقيقة."
    days, hours, minutes, seconds = breakdown(total_seconds)
    pieces = []
    for value, label in zip((days, hours, minutes, seconds), ("يوم", "ساعة", "دقيقة", "ثانية")):
        if value == 0 and skip_zero:
            continue
        pieces.append(str(value) + " " + label)
    if not pieces:
        return "0 ثانية"
    return " و ".join(pieces)


def format_en(total_seconds, skip_zero=True):
    "تنسيق مثل: 2d 3h 5m."
    days, hours, minutes, seconds = breakdown(total_seconds)
    pieces = []
    for value, label in zip((days, hours, minutes, seconds), ("d", "h", "m", "s")):
        if value == 0 and skip_zero:
            continue
        pieces.append(str(value) + label)
    return " ".join(pieces) if pieces else "0s"


def clock(total_seconds, show_hours_if_zero=False):
    "تنسيق ساعة رقمية HH:MM:SS أو MM:SS."
    days, hours, minutes, seconds = breakdown(total_seconds)
    hours += days * 24
    if hours or show_hours_if_zero:
        return "{:02d}:{:02d}:{:02d}".format(hours, minutes, seconds)
    return "{:02d}:{:02d}".format(minutes, seconds)


def parse(text):
    "يحلل نص مدة مثل 1d 2h 30m أو 90s إلى ثوانٍ."
    data = str(text or "").strip().lower()
    if not data:
        raise ValueError("empty duration")
    if data.isdigit():
        return int(data)
    pattern = _re.compile(r"(\d+)\s*([dhms])\b")
    total = 0
    matched = False
    for value, unit in pattern.findall(data):
        if unit not in _PARSE_UNITS:
            raise ValueError("unknown unit: " + unit)
        total += int(value) * _PARSE_UNITS[unit]
        matched = True
    if not matched:
        raise ValueError("cannot parse duration: " + str(text))
    return total


def to_minutes(total_seconds, round_up=False):
    "المدة بالدقائق."
    if round_up:
        return -(-int(total_seconds) // 60)
    return int(total_seconds) // 60


def to_hours(total_seconds, round_up=False):
    "المدة بالساعات."
    if round_up:
        return -(-int(total_seconds) // 3600)
    return int(total_seconds) // 3600


def between(start_ts, end_ts):
    "المدة بين طابعين زمنيين (ثوانٍ)."
    delta = end_ts - start_ts
    if delta < 0:
        raise ValueError("end before start")
    return delta


def compact(total_seconds):
    "أقصر تمثيل: 90 -> 1.5m، 3600 -> 1h."
    total = int(total_seconds)
    if total < 0:
        raise ValueError("negative duration")
    if total >= 86400:
        days, hours, _m, _s = breakdown(total)
        return str(days) + "d" + (str(hours) + "h" if hours else "")
    if total >= 3600:
        _d, hours, minutes, _s = breakdown(total)
        return str(hours) + "h" + (str(minutes) + "m" if minutes else "")
    if total >= 60:
        _d, _h, minutes, seconds = breakdown(total)
        return str(minutes) + "m" + (str(seconds) + "s" if seconds else "")
    return str(total) + "s"


__all__ = [
    "breakdown", "format_ar", "format_en", "clock", "parse",
    "to_minutes", "to_hours", "between", "compact",
]
