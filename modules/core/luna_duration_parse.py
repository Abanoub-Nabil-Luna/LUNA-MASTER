"""luna_duration_parse — قراءة وكتابة المدد.

صيغ مثل 1h30m وPT1H30M و90 دقيقة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

UNIT_SECONDS = {
    "w": 604800, "أسبوع": 604800,
    "d": 86400, "يوم": 86400,
    "h": 3600, "س": 3600, "ساعة": 3600,
    "m": 60, "د": 60, "دقيقة": 60,
    "s": 1, "ث": 1, "ثانية": 1,
}


def parse_compact(text):
    "يقرأ صيغة مثل 1h30m أو 2d4h."
    text = str(text or "").strip().lower()
    if not text:
        raise ValueError("empty duration")
    matches = _re.findall(r"(\d+(?:\.\d+)?)\s*([a-z\u0600-\u06FF]+)", text)
    if not matches:
        raise ValueError("unparsable duration: " + text)
    total = 0.0
    consumed = 0
    for value, unit in matches:
        if unit not in UNIT_SECONDS:
            raise ValueError("unknown unit: " + unit)
        total += float(value) * UNIT_SECONDS[unit]
        consumed += 1
    if consumed == 0:
        raise ValueError("no parts in: " + text)
    return total


def parse_iso8601(text):
    "يقرأ ISO-8601 مثل PT1H30M أو P2D."
    text = str(text or "").strip().upper()
    match = _re.match(r"^P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$", text)
    if not match:
        raise ValueError("bad iso duration: " + text)
    weeks, days, hours, minutes, seconds = match.groups()
    total = 0.0
    total += float(weeks or 0) * 604800
    total += float(days or 0) * 86400
    total += float(hours or 0) * 3600
    total += float(minutes or 0) * 60
    total += float(seconds or 0)
    if total == 0:
        raise ValueError("empty duration: " + text)
    return total


def parse_hhmmss(text):
    "يقرأ 01:30:00 أو 45:30."
    parts = str(text or "").strip().split(":")
    if not 1 <= len(parts) <= 3:
        raise ValueError("bad time parts")
    total = 0.0
    for part in parts:
        if not part.isdigit():
            raise ValueError("bad part: " + part)
    for part in parts:
        total = total * 60 + float(part)
    return total


def format_compact(seconds):
    "يكتب 5400 كـ 1h30m."
    seconds = float(seconds)
    if seconds < 0:
        raise ValueError("negative duration")
    if seconds == 0:
        return "0s"
    parts = []
    for unit, size in (("w", 604800), ("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        if seconds >= size:
            count = int(seconds // size)
            seconds -= count * size
            parts.append(str(count) + unit)
    return "".join(parts)


def format_iso8601(seconds):
    "يكتب 5400 كـ PT1H30M."
    seconds = float(seconds)
    if seconds < 0:
        raise ValueError("negative duration")
    if seconds == 0:
        return "PT0S"
    out = "P"
    days = int(seconds // 86400)
    seconds -= days * 86400
    hours = int(seconds // 3600)
    seconds -= hours * 3600
    minutes = int(seconds // 60)
    seconds -= minutes * 60
    if days:
        out += str(days) + "D"
    time_part = ""
    if hours:
        time_part += str(hours) + "H"
    if minutes:
        time_part += str(minutes) + "M"
    if seconds or not time_part:
        rendered = ("%g" % seconds) if seconds % 1 else str(int(seconds))
        time_part += rendered + "S"
    if time_part:
        out += "T" + time_part
    return out


def format_clock(seconds, show_hours=True):
    "صيغة ساعة: 01:30:00."
    seconds = int(max(0, float(seconds)))
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if show_hours:
        return ":".join(str(v).zfill(2) for v in (hours, minutes, secs))
    return ":".join(str(v).zfill(2) for v in (minutes, secs))


def round_to_unit(seconds, unit="m"):
    "يقرب المدة لأقرب وحدة."
    if unit not in UNIT_SECONDS:
        raise ValueError("unknown unit: " + unit)
    size = UNIT_SECONDS[unit]
    return int(round(float(seconds) / size)) * size


def split_work_rest(total, work, rest):
    "يقسم مدة إلى جلسات عمل وراحة."
    total = float(total)
    work = float(work)
    rest = float(rest)
    if work <= 0 or rest < 0 or total <= 0:
        raise ValueError("bad pomodoro args")
    sessions = []
    remaining = total
    while remaining >= work:
        sessions.append(("work", min(work, remaining)))
        remaining -= work
        if remaining > 0:
            take_rest = min(rest, remaining)
            sessions.append(("rest", take_rest))
            remaining -= take_rest
    return sessions


__all__ = [
    "UNIT_SECONDS", "parse_compact", "parse_iso8601", "parse_hhmmss",
    "format_compact", "format_iso8601", "format_clock", "round_to_unit",
    "split_work_rest",
]
