# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص أيام نهاية الأسبوع (luna_weekend_days_check).

يعرف إن كان اسم يوم عربي من أيام نهاية الأسبوع، حتميًا.

العقد:
- نهاية الأسبوع يومان حصرًا: الجمعة والسبت.
- اليوم يجب أن يكون اسم يوم من السبعة حصرًا؛ وغيره مرفوض
  برسالة عربية.
- النتيجة منطقية حقيقية أو زائفة لا شيء ثالث.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا تقويم فعلي.
"""

__all__ = ["WeekendCheckError", "WEEK_DAYS", "WEEKEND_DAYS", "is_weekend"]

WEEK_DAYS = (
    "الإثنين", "الثلاثاء", "الأربعاء", "الخميس",
    "الجمعة", "السبت", "الأحد",
)

WEEKEND_DAYS = ("الجمعة", "السبت")


class WeekendCheckError(ValueError):
    """خطأ فحص نهاية الأسبوع — الرسائل عربية للمستخدم."""


def is_weekend(day_name):
    """يعيد true إن كان اليوم من نهاية الأسبوع.

    أمثلة:
    - "الجمعة" تعطي true، و"الأحد" تعطي false.

    العقد: اليوم المجهول مرفوض؛ والنتيجة منطقية حصرًا.
    """
    if not isinstance(day_name, str):
        raise WeekendCheckError("اسم اليوم يجب أن يكون نصًا")
    if day_name not in WEEK_DAYS:
        raise WeekendCheckError("اسم يوم غير معروف: " + day_name)
    return day_name in WEEKEND_DAYS
