"""luna_age_calc — حساب الأعمار والفوارق الزمنية بدقة التقويم.

سنوات/أشهر/أيام، العمر بيوم محدد، وأعمار فئوية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import datetime as _dt


def _norm(day):
    return day if isinstance(day, _dt.date) else _dt.date.fromisoformat(str(day))


def age_breakdown(birth, on=None):
    "يرجع (سنوات، أشهر، أيام) من تاريخ الميلاد حتى تاريخ مرجعي."
    birth = _norm(birth)
    ref = _norm(on) if on is not None else _dt.date.today()
    if ref < birth:
        raise ValueError("reference date is before birth")
    years = ref.year - birth.year
    months = ref.month - birth.month
    days = ref.day - birth.day
    if days < 0:
        months -= 1
        import calendar as _cal
        prev_month = ref.month - 1 or 12
        prev_year = ref.year - (1 if ref.month == 1 else 0)
        days += _cal.monthrange(prev_year, prev_month)[1]
    if months < 0:
        years -= 1
        months += 12
    return years, months, days


def age_years(birth, on=None):
    "العمر بالسنوات فقط."
    return age_breakdown(birth, on)[0]


def age_months_total(birth, on=None):
    "العمر الكلي بالأشهر."
    years, months, _days = age_breakdown(birth, on)
    return years * 12 + months


def age_days(birth, on=None):
    "العمر الكلي بالأيام."
    birth = _norm(birth)
    ref = _norm(on) if on is not None else _dt.date.today()
    if ref < birth:
        raise ValueError("reference date is before birth")
    return (ref - birth).days


def is_birthday(birth, on=None):
    "هل اليوم عيد ميلاد (مع دعم 29 فبراير في السنوات العادية)؟"
    birth = _norm(birth)
    ref = _norm(on) if on is not None else _dt.date.today()
    if birth.month == 2 and birth.day == 29:
        import calendar as _cal
        last_feb = _cal.monthrange(ref.year, 2)[1]
        return ref.month == 2 and ref.day == min(29, last_feb)
    return ref.month == birth.month and ref.day == birth.day


def next_birthday(birth, on=None):
    "تاريخ عيد الميلاد القادم."
    birth = _norm(birth)
    ref = _norm(on) if on is not None else _dt.date.today()
    import calendar as _cal
    def birthday_in(year):
        if birth.month == 2 and birth.day == 29:
            last = _cal.monthrange(year, 2)[1]
            return _dt.date(year, 2, min(29, last))
        return _dt.date(year, birth.month, birth.day)
    candidate = birthday_in(ref.year)
    if candidate <= ref:
        candidate = birthday_in(ref.year + 1)
    return candidate


def days_until_birthday(birth, on=None):
    "الأيام المتبقية حتى عيد الميلاد القادم."
    birth = _norm(birth)
    ref = _norm(on) if on is not None else _dt.date.today()
    return (next_birthday(birth, ref) - ref).days


def age_group_label(birth, on=None):
    "فئة عمرية عربية مبسطة."
    years = age_years(birth, on)
    if years < 0:
        raise ValueError("negative age")
    if years < 13:
        return "طفل"
    if years < 18:
        return "مراهق"
    if years < 40:
        return "شاب"
    if years < 60:
        return "بالغ"
    return "كبير"


def diff_breakdown(start, end):
    "فارق زمني عام (سنوات، أشهر، أيام) بين أي تاريخين."
    if _norm(end) < _norm(start):
        raise ValueError("end is before start")
    return age_breakdown(start, end)


def humanize_age(birth, on=None):
    "وصف نصي عربي للعمر."
    years, months, days = age_breakdown(birth, on)
    parts = []
    if years:
        parts.append(str(years) + " سنة")
    if months:
        parts.append(str(months) + " شهر")
    if days or not parts:
        parts.append(str(days) + " يوم")
    return " و ".join(parts)


__all__ = [
    "age_breakdown", "age_years", "age_months_total", "age_days",
    "is_birthday", "next_birthday", "days_until_birthday",
    "age_group_label", "diff_breakdown", "humanize_age",
]
