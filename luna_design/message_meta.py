"""Pure helpers for VEIO message timestamps and reveal pacing."""
from __future__ import annotations
from datetime import datetime

_AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
_AM_PM_AR = {"AM": "ص", "PM": "م"}

def stamp(now=None):
    return (now or datetime.now()).isoformat(timespec="seconds")

def _parse(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None

def format_time(value, rtl=True, now=None):
    moment = _parse(value)
    if moment is None:
        return ""
    hour = moment.hour % 12 or 12
    marker = "PM" if moment.hour >= 12 else "AM"
    clock = f"{hour}:{moment.minute:02d}"
    if rtl:
        clock = f"{clock} {_AM_PM_AR[marker]}".translate(_AR)
    else:
        clock = f"{clock} {marker}"
    today = (now or datetime.now()).date()
    if moment.date() != today:
        day = f"{moment.day}/{moment.month}"
        if rtl:
            day = day.translate(_AR)
        return f"{day}  {clock}"
    return clock

def reveal_steps(text, target_ms=900, frame_ms=24, min_chars=40):
    text = str(text or "")
    total = len(text)
    if total < min_chars:
        return [total]
    frames = max(4, min(60, target_ms // max(frame_ms, 1)))
    raw = [max(1, round(total * (i / frames) ** 0.8)) for i in range(1, frames + 1)]
    steps = []
    fence = chr(96) * 3
    for end in raw:
        end = min(end, total)
        if end < total:
            while end < total and not text[end].isspace():
                end += 1
        if end < total and text[:end].count(fence) % 2:
            close = text.find(fence, end)
            end = total if close < 0 else min(total, close + 3)
        if not steps or end > steps[-1]:
            steps.append(end)
    if not steps or steps[-1] != total:
        steps.append(total)
    return steps
