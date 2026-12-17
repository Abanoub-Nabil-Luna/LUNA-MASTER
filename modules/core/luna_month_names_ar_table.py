# -*- coding: utf-8 -*-
"""وحدة LUNA — جدول الشهور العربية (luna_month_names_ar_table).

جدول حتمي لأسماء الشهور الميلادية بالعربية مع عدد أيام كل شهر
وقاعدة كبيسة فبراير الصريحة — بلا ساعة ولا تقويم خارجي.

العقد:
- الأشهر 1..12 فقط؛ والاسم يجب أن يطابق جدولًا ثابتًا مطابقة تامة.
- قاعدة الكبيسة: يقبل القسمة على 4 وليس على 100، أو على 400.
- فبراير 28 أو 29 حسب القاعدة؛ وباقي الشهور بجداولها الثابتة.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, Tuple

__all__ = ["MonthTableError", "MONTH_NAMES_AR", "month_name", "month_index", "days_in_month", "is_leap_year"]


class MonthTableError(ValueError):
    """خطأ جدول الشهور — الرسائل عربية للمستخدم."""


MONTH_NAMES_AR: Tuple[str, ...] = (
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
)

_MONTH_DAYS: Dict[int, int] = {
    1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30,
    7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31,
}


def _require_month(month) -> None:
    """يفرض شهرًا صحيحًا بين 1 و12."""
    if not isinstance(month, int) or isinstance(month, bool):
        raise MonthTableError("رقم الشهر يجب أن يكون عددًا صحيحًا")
    if month < 1 or month > 12:
        raise MonthTableError("رقم الشهر يجب أن يكون بين 1 و12، ووصل: " + str(month))


def is_leap_year(year: int) -> bool:
    """يحكم على كبيسة السنة بالقاعدة الصريحة في العقد.

    العقد: السنة عدد صحيح ≥ 1؛ والقاعدة 4/100/400 القياسية.
    """
    if not isinstance(year, int) or isinstance(year, bool) or year < 1:
        raise MonthTableError("السنة يجب أن تكون عددًا صحيحًا 1 على الأقل")
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def month_name(month: int) -> str:
    """يعيد اسم الشهر بالعربية من الجدول الثابت.

    العقد: الاسم يطابق MONTH_NAMES_AR[month - 1] حرفيًا.
    """
    _require_month(month)
    return MONTH_NAMES_AR[month - 1]


def month_index(name: str) -> int:
    """يعيد رقم الشهر من اسمه بمطابقة تامة.

    العقد: الاسم غير الموجود في الجدول مرفوض؛ والناتج 1..12.
    """
    if not isinstance(name, str):
        raise MonthTableError("اسم الشهر يجب أن يكون نصًا")
    trimmed = name.strip()
    for index, candidate in enumerate(MONTH_NAMES_AR, start=1):
        if candidate == trimmed:
            return index
    raise MonthTableError("اسم شهر غير معروف: " + name)


def days_in_month(month: int, year: int) -> int:
    """يعيد عدد أيام الشهر في سنة معينة.

    العقد: فبراير 29 في الكبيسة و28 فيما سواها؛ وباقي الشهور بجدولها
    الثابت غير المتأثر بالسنة.
    """
    _require_month(month)
    if month == 2:
        return 29 if is_leap_year(year) else 28
    return _MONTH_DAYS[month]
