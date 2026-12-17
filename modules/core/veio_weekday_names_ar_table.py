# -*- coding: utf-8 -*-
"""وحدة VEIO — جدول أيام الأسبوع العربية (veio_weekday_names_ar_table).

جدول حتمي لأسماء أيام الأسبوع بالعربية بترتيب ISO (الفهرس 0 = الاثنين
و6 = الأحد)، مع قاعدة عطلة نهاية الأسبوع الجمعة والسبت صريحة —
بلا ساعة ولا تقويم خارجي.

العقد:
- الفهارس 0..6 فقط؛ والاسم يجب أن يطابق جدولًا ثابتًا مطابقة تامة.
- عطلة نهاية الأسبوع: الجمعة (4) والسبت (5) بالترتيب المعتمد.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Tuple

__all__ = ["WeekdayError", "WEEKDAYS_AR", "WEEKEND_INDICES", "weekday_name", "weekday_index", "is_weekend"]


class WeekdayError(ValueError):
    """خطأ جدول الأسبوع — الرسائل عربية للمستخدم."""


WEEKDAYS_AR: Tuple[str, ...] = (
    "الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد",
)

WEEKEND_INDICES = frozenset([4, 5])


def _require_index(index) -> None:
    """يفرض فهرس يوم صحيحًا بين 0 و6."""
    if not isinstance(index, int) or isinstance(index, bool):
        raise WeekdayError("فهرس اليوم يجب أن يكون عددًا صحيحًا")
    if index < 0 or index > 6:
        raise WeekdayError("فهرس اليوم يجب أن يكون بين 0 و6، ووصل: " + str(index))


def weekday_name(index: int) -> str:
    """يعيد اسم اليوم بالعربية من الجدول الثابت.

    العقد: الاسم يطابق WEEKDAYS_AR[index] حرفيًا.
    """
    _require_index(index)
    return WEEKDAYS_AR[index]


def weekday_index(name: str) -> int:
    """يعيد فهرس اليوم من اسمه بمطابقة تامة.

    العقد: الاسم غير الموجود في الجدول مرفوض؛ والناتج 0..6.
    """
    if not isinstance(name, str):
        raise WeekdayError("اسم اليوم يجب أن يكون نصًا")
    trimmed = name.strip()
    for index, candidate in enumerate(WEEKDAYS_AR):
        if candidate == trimmed:
            return index
    raise WeekdayError("اسم يوم غير معروف: " + name)


def is_weekend(index: int) -> bool:
    """يحكم أن اليوم من عطلة نهاية الأسبوع (الجمعة والسبت).

    العقد: النتيجة True للفهرسين 4 و5 فقط.
    """
    _require_index(index)
    return index in WEEKEND_INDICES
