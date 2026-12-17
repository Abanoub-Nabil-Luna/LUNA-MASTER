"""luna_cron_parse — تحليل وتفسير تعابير cron.

خمسة حقول: دقيقة ساعة يوم شهر أسبوع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MONTH_NAMES = ("jan", "feb", "mar", "apr", "may", "jun",
               "jul", "aug", "sep", "oct", "nov", "dec")
DAY_NAMES = ("sun", "mon", "tue", "wed", "thu", "fri", "sat")

FIELD_LIMITS = {
    "minute": (0, 59),
    "hour": (0, 23),
    "day": (1, 31),
    "month": (1, 12),
    "weekday": (0, 7),
}

FIELD_ORDER = ("minute", "hour", "day", "month", "weekday")


def _resolve_name(token, names):
    "يحوّل اسم شهر/يوم إلى رقم."
    low = str(token).strip().lower()
    for index, name in enumerate(names):
        if low == name or low == name[:3]:
            return index if names is DAY_NAMES else index + 1
    raise ValueError("unknown name: " + token)


def parse_field(field, kind):
    "يحلل حقلًا واحدًا إلى مجموعة قيم."
    low_bound, high_bound = FIELD_LIMITS[kind]
    names = DAY_NAMES if kind == "weekday" else MONTH_NAMES
    values = set()
    for part in str(field).split(","):
        part = part.strip()
        if not part:
            raise ValueError("empty field part in " + str(field))
        step = 1
        if "/" in part:
            base, _, step_text = part.partition("/")
            step = int(step_text)
            if step <= 0:
                raise ValueError("bad step in " + part)
        else:
            base = part
        if base == "*":
            start, end = low_bound, high_bound
        elif "-" in base:
            start_text, _, end_text = base.partition("-")
            start = _resolve_bound(start_text, names, low_bound)
            end = _resolve_bound(end_text, names, low_bound)
            if end < start:
                raise ValueError("reversed range: " + base)
        else:
            start = _resolve_bound(base, names, low_bound)
            end = start
        value = start
        while value <= end:
            values.add(value)
            value += step
    if kind == "weekday":
        normalized = set()
        for value in values:
            normalized.add(0 if value == 7 else value)
        values = normalized
    return values


def _resolve_bound(token, names, low_bound):
    "يفسر حدًا رقميًا أو اسمًا."
    token = str(token).strip()
    if not token:
        raise ValueError("empty bound")
    if token.isdigit():
        return int(token)
    if len(token) >= 3 and token.isalpha():
        return _resolve_name(token, names)
    raise ValueError("bad bound: " + token)


def validate(expr):
    "هل تعبير cron صالح؟"
    try:
        parse(expr)
        return True
    except ValueError:
        return False


def parse(expr):
    "يحلل تعبير cron إلى حقول قيم."
    parts = str(expr).split()
    if len(parts) != 5:
        raise ValueError("cron needs 5 fields: " + str(expr))
    result = {}
    for kind, field in zip(FIELD_ORDER, parts):
        result[kind] = parse_field(field, kind)
    return result


def matches(expr, minute, hour, day, month, weekday):
    "هل لحظة معينة تطابق التعبير؟"
    fields = parse(expr)
    if minute not in fields["minute"]:
        return False
    if hour not in fields["hour"]:
        return False
    if month not in fields["month"]:
        return False
    day_ok = day in fields["day"]
    week_ok = weekday % 7 in fields["weekday"]
    day_restricted = fields["day"] != set(range(1, 32))
    week_restricted = fields["weekday"] != set(range(0, 7))
    if day_restricted and week_restricted:
        return day_ok or week_ok
    return day_ok and week_ok


def describe(expr):
    "وصف عربي مبسط للتعبير."
    fields = parse(expr)
    minutes = sorted(fields["minute"])
    hours = sorted(fields["hour"])
    if minutes == list(range(0, 60)) and hours == list(range(0, 24)):
        return "كل دقيقة"
    if len(minutes) == 1 and len(hours) == 1:
        return "يوميًا عند " + str(hours[0]).zfill(2) + ":" + str(minutes[0]).zfill(2)
    if len(hours) == 24 and len(minutes) <= 2 and set(minutes) == {0}:
        return "كل ساعة"
    return "مجدول مخصص"


def next_minute_values(expr, limit=5):
    "أول دقائق مطابقة داخل اليوم (ترتيب)."
    fields = parse(expr)
    out = []
    for hour in sorted(fields["hour"]):
        for minute in sorted(fields["minute"]):
            out.append((hour, minute))
            if len(out) >= limit:
                return out
    return out


__all__ = [
    "MONTH_NAMES", "DAY_NAMES", "FIELD_LIMITS", "FIELD_ORDER",
    "parse_field", "validate", "parse", "matches", "describe",
    "next_minute_values",
]
