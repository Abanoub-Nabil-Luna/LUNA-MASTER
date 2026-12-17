# -*- coding: utf-8 -*-
"""وحدة LUNA — قواعد السنة الكبيسة (luna_leap_year_rules).

قواعد غريغورية حتمية: القابلية للقسمة على 4 ما عدا مئويات غير
قابلة للقسمة على 400، وطول الشهر من جدول — بلا ساعة.

العقد:
- سنة كبيسة: تقبل القسمة على 4 ولا تقبل على 100، أو تقبل على 400.
- النطاق المدعوم 1..9999؛ وخارجه مرفوض برسالة تذكر النطاق.
- طول الشهر: جدول حرفي، وفبراير 29 في الكبيسة و28 في العادية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["LeapYearError", "MONTH_DAYS", "is_leap_year", "days_in_month"]


class LeapYearError(ValueError):
    """خطأ قواعد السنة الكبيسة — الرسائل عربية للمستخدم."""


MONTH_DAYS = {1: 31, 2: 28, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}


def _require_year(year) -> None:
    """يفرض سنة صحيحة ضمن 1..9999."""
    if isinstance(year, bool) or not isinstance(year, int):
        raise LeapYearError("السنة يجب أن تكون عددًا صحيحًا")
    if year < 1 or year > 9999:
        raise LeapYearError("السنة خارج النطاق المدعوم 1..9999، ووصل: " + str(year))


def is_leap_year(year: int) -> bool:
    """يفحص كون السنة غريغورية كبيسة.

    أمثلة:
    - 2000 و2024 كبيستان، و1900 و2023 ليستا.

    العقد: القاعدة حتمية: القسمة على 4 و(ليست على 100 أو على 400).
    """
    _require_year(year)
    if year % 400 == 0:
        return True
    if year % 100 == 0:
        return False
    return year % 4 == 0


def days_in_month(year: int, month: int) -> int:
    """يعيد عدد أيام الشهر في سنة معطاة.

    أمثلة:
    - (2024, 2) تعطي 29 و(2023, 2) تعطي 28 و(2024, 4) تعطي 30.

    العقد: الشهر 1..12 حصرًا؛ والجدول حرفي مع تعديل فبراير فقط.
    """
    _require_year(year)
    if isinstance(month, bool) or not isinstance(month, int):
        raise LeapYearError("الشهر يجب أن يكون عددًا صحيحًا")
    if month < 1 or month > 12:
        raise LeapYearError("الشهر خارج النطاق 1..12، ووصل: " + str(month))
    if month == 2 and is_leap_year(year):
        return 29
    return MONTH_DAYS[month]
