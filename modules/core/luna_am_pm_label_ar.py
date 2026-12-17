# -*- coding: utf-8 -*-
"""وحدة LUNA — وسم الفترة اليومية بالعربية (luna_am_pm_label_ar).

يترجم ساعة اليوم 0 إلى 23 إلى وسم فترة عربي ثابت، حتميًا.

العقد:
- الفترات الخمس حصرًا: صباحًا وظهرًا وعصرًا ومساءً وليلًا.
- الحدود: 0-11 صباحًا، 12-15 ظهرًا، 16-18 عصرًا، 19-22 مساءً،
  23 ليلًا.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة نظام.
"""

__all__ = ["DayPeriodError", "DAY_PERIODS", "day_period_label"]

DAY_PERIODS = ("صباحًا", "ظهرًا", "عصرًا", "مساءً", "ليلًا")


class DayPeriodError(ValueError):
    """خطأ وسم الفترة اليومية — الرسائل عربية للمستخدم."""


def day_period_label(hour):
    """يعيد وسم الفترة العربية للساعة 0 إلى 23.

    أمثلة:
    - 9 تعطي "صباحًا"، و13 تعطي "ظهرًا"، و17 تعطي "عصرًا"،
      و21 تعطي "مساءً"، و23 تعطي "ليلًا".

    العقد: النتيجة من الأسماء الخمسة حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(hour, bool) or not isinstance(hour, int):
        raise DayPeriodError("الساعة يجب أن تكون عددًا صحيحًا")
    if hour < 0 or hour > 23:
        raise DayPeriodError("الساعة خارج المدى من 0 إلى 23")
    if hour <= 11:
        return DAY_PERIODS[0]
    if hour <= 15:
        return DAY_PERIODS[1]
    if hour <= 18:
        return DAY_PERIODS[2]
    if hour <= 22:
        return DAY_PERIODS[3]
    return DAY_PERIODS[4]
