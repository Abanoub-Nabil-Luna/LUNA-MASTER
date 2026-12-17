"""luna_date_range — نطاقات تواريخ وتكرارات (يومي، أسبوعي، شهري) بلا مكتبات.

على datetime.date القياسية مع تجاوز نهايات الشهر وعدّ الأيام.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _dt


def parse_date(text):
    "يحلل تاريخ ISO (YYYY-MM-DD) أو يرفع خطأ."
    try:
        return _dt.date.fromisoformat(str(text or "").strip())
    except ValueError as exc:
        raise ValueError("invalid date: " + str(text)) from exc


def parse_or_none(text):
    "تحليل متسامح: يرجع None لغير الصالح."
    try:
        return parse_date(text)
    except ValueError:
        return None


def days_between(start, end):
    "عدد الأيام بين تاريخين (سالب لو معكوس)."
    a = start if isinstance(start, _dt.date) else parse_date(start)
    b = end if isinstance(end, _dt.date) else parse_date(end)
    return (b - a).days


def iterate_days(start, end, step=1):
    "يولد تواريخ من البداية للنهاية بخطوة أيام."
    a = start if isinstance(start, _dt.date) else parse_date(start)
    b = end if isinstance(end, _dt.date) else parse_date(end)
    if step <= 0:
        raise ValueError("step must be positive")
    out = []
    current = a
    while current <= b:
        out.append(current)
        current += _dt.timedelta(days=step)
    return out


def iterate_weeks(start, end, weekday=0):
    "يولد أيام أسبوع محددة (0=اثنين) داخل النطاق."
    out = []
    for day in iterate_days(start, end):
        if day.weekday() == weekday:
            out.append(day)
    return out


def _add_months_safe(day, months):
    "يضيف أشهرًا مع قصر اليوم على نهاية الشهر."
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    import calendar as _cal
    last = _cal.monthrange(year, month)[1]
    return _dt.date(year, month, min(day.day, last))


def iterate_months(start, end, step=1, preserve_eom=False):
    "يولد تواريخ شهريًا مع تعامل آمن مع نهايات الشهور."
    a = start if isinstance(start, _dt.date) else parse_date(start)
    b = end if isinstance(end, _dt.date) else parse_date(end)
    if step <= 0:
        raise ValueError("step must be positive")
    out = []
    import calendar as _cal
    eom_anchor = a.day == _cal.monthrange(a.year, a.month)[1]
    count = 0
    while True:
        candidate = _add_months_safe(a, step * count)
        if preserve_eom and eom_anchor:
            import calendar as _cal2
            last = _cal2.monthrange(candidate.year, candidate.month)[1]
            candidate = candidate.replace(day=last)
        if candidate > b:
            break
        out.append(candidate)
        count += 1
    return out


def month_starts(start, end):
    "أول يوم لكل شهر في النطاق."
    out = []
    a = start if isinstance(start, _dt.date) else parse_date(start)
    b = end if isinstance(end, _dt.date) else parse_date(end)
    cursor = _dt.date(a.year, a.month, 1)
    while cursor <= b:
        if cursor >= a:
            out.append(cursor)
        cursor = _add_months_safe(cursor, 1)
    return out


def quarters_in(start, end):
    "أرباع السنة الممثلة بأول أيامها داخل النطاق."
    out = []
    a = start if isinstance(start, _dt.date) else parse_date(start)
    b = end if isinstance(end, _dt.date) else parse_date(end)
    year = a.year
    quarter = (a.month - 1) // 3
    while True:
        month = quarter * 3 + 1
        cursor = _dt.date(year, month, 1)
        if cursor > b:
            break
        if cursor >= a:
            out.append(cursor)
        quarter += 1
        if quarter == 4:
            quarter = 0
            year += 1
    return out


def is_weekend(day, weekend={4, 5}):
    "هل يوم نهاية أسبوع (جمعة وسبت افتراضيًا كمصر)."
    return day.weekday() in weekend


def split_range(start, end, parts):
    "يقسم نطاقًا إلى أجزاء متساوية تقريبًا من أزواج (بداية، نهاية)."
    total = days_between(start, end)
    if parts <= 0:
        raise ValueError("parts must be positive")
    if total < 0:
        raise ValueError("start must be <= end")
    out = []
    a = start if isinstance(start, _dt.date) else parse_date(start)
    b = end if isinstance(end, _dt.date) else parse_date(end)
    chunk = total // parts
    extra = total % parts
    cursor = a
    for i in range(parts):
        span = chunk + (1 if i < extra else 0)
        piece_end = cursor + _dt.timedelta(days=span)
        out.append((cursor, min(piece_end, b)))
        cursor = piece_end + _dt.timedelta(days=1)
    return out


__all__ = [
    "parse_date", "parse_or_none", "days_between", "iterate_days",
    "iterate_weeks", "iterate_months", "month_starts", "quarters_in",
    "is_weekend", "split_range",
]
