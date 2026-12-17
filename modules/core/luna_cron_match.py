"""luna_cron_match — مطابقة تعابير cron خماسية الحقول بلا مكتبات.

دعم: أرقام، نطاقات، خطوات */n، قوائم، أسماء شهور وأيام، وكلمة *.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _dt

_MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
           "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}
_DAYS = {"sun": 0, "mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6}


def _expand_field(field, low, high, names=None):
    "يوسع حقلًا واحدًا إلى مجموعة قيم مسموحة."
    allowed = set()
    for part in str(field).split(","):
        part = part.strip().lower()
        if not part:
            continue
        step = 1
        if "/" in part:
            part, _, step_text = part.partition("/")
            if not step_text.isdigit() or int(step_text) == 0:
                raise ValueError("invalid step: " + step_text)
            step = int(step_text)
            if part == "*":
                start, end = low, high
            else:
                start, end = _range_bounds(part, low, high, names)
        elif part == "*":
            start, end = low, high
        else:
            start, end = _range_bounds(part, low, high, names)
            if start == end:
                allowed.add(start)
                continue
        for value in range(start, end + 1, step):
            allowed.add(value)
    if not allowed:
        raise ValueError("empty field: " + str(field))
    return allowed


def _resolve(token, names, low, high):
    token = token.strip().lower()
    if names and token in names:
        return names[token]
    if not token.isdigit():
        raise ValueError("invalid token: " + token)
    return int(token)


def _range_bounds(part, low, high, names):
    "يحل نطاق a-b أو قيمة مفردة."
    if "-" in part:
        a, _, b = part.partition("-")
        start = _resolve(a, names, low, high)
        end = _resolve(b, names, low, high)
        if start < low or end > high or start > end:
            raise ValueError("invalid range: " + part)
        return start, end
    value = _resolve(part, names, low, high)
    if value < low or value > high:
        raise ValueError("value out of range: " + part)
    return value, value


def parse_cron(expression):
    "يحلل تعبير cron إلى مجموعات الحقول الخمسة."
    fields = str(expression or "").split()
    if len(fields) != 5:
        raise ValueError("cron needs 5 fields: minute hour dom month dow")
    minute = _expand_field(fields[0], 0, 59)
    hour = _expand_field(fields[1], 0, 23)
    dom = _expand_field(fields[2], 1, 31)
    month = _expand_field(fields[3], 1, 12, _MONTHS)
    dow = _expand_field(fields[4], 0, 6, _DAYS)
    return {"minute": minute, "hour": hour, "dom": dom, "month": month, "dow": dow}


def matches(expression, moment):
    "هل لحظة معينة تطابق التعبير؟"
    moment = moment if isinstance(moment, _dt.datetime) else _dt.datetime.combine(_norm_date(moment), _dt.time(0, 0))
    fields = parse_cron(expression)
    if moment.minute not in fields["minute"]:
        return False
    if moment.hour not in fields["hour"]:
        return False
    if moment.month not in fields["month"]:
        return False
    if moment.day not in fields["dom"]:
        return False
    if moment.weekday() % 7 not in _py_dow(fields["dow"]):
        return False
    return True


def _norm_date(day):
    return day if isinstance(day, _dt.date) else _dt.date.fromisoformat(str(day))


def _py_dow(cron_dow_set):
    "يحول أيام cron (0=أحد) إلى أرقام بايثون (0=اثنين)."
    return {(d - 1) % 7 for d in cron_dow_set}


def next_fire(expression, after):
    "أقرب لحظة إطلاق قادمة بعد لحظة معينة (بحث دقيقة بدقيقة حتى سنة)."
    fields = parse_cron(expression)
    cursor = (after if isinstance(after, _dt.datetime) else _dt.datetime.combine(_norm_date(after), _dt.time(0, 0))) + _dt.timedelta(minutes=1)
    cursor = cursor.replace(second=0, microsecond=0)
    limit = after + _dt.timedelta(days=366)
    py_dow = _py_dow(fields["dow"])
    while cursor <= limit:
        if (cursor.minute in fields["minute"] and cursor.hour in fields["hour"]
                and cursor.month in fields["month"] and cursor.day in fields["dom"]
                and cursor.weekday() in py_dow):
            return cursor
        cursor += _dt.timedelta(minutes=1)
    raise ValueError("no fire time within one year")


def describe(expression):
    "وصف عربي مبسط للتعبير."
    fields = parse_cron(expression)
    if fields["minute"] == set(range(60)) and fields["hour"] == set(range(24)):
        return "كل دقيقة"
    if fields["hour"] == set(range(24)):
        return "كل يوم في الدقائق " + str(sorted(fields["minute"]))
    if fields["dom"] == set(range(1, 32)) and fields["month"] == set(range(1, 13)):
        return "أوقات محددة يوميًا: " + format_times(fields)
    return "جدول مخصص"


def format_times(fields):
    "يلخص الحقول في نص أوقات."
    times = []
    for hour in sorted(fields["hour"]):
        for minute in sorted(fields["minute"]):
            times.append("{:02d}:{:02d}".format(hour, minute))
    return ", ".join(times)


__all__ = ["parse_cron", "matches", "next_fire", "describe", "format_times"]
