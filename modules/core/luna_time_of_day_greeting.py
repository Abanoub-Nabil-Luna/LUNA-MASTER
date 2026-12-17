# -*- coding: utf-8 -*-
"""وحدة LUNA — تحية الوقت اليومي (luna_time_of_day_greeting).

يعيد تحية عربية ثابتة حسب ساعة اليوم (0..23) من جدول حرفي —
نصوص خالصة بلا ساعة حية.

العقد:
- الساعة عدد صحيح 0..23؛ وخارجها أو غير الصحيح مرفوض برسالة
  تذكر النطاق.
- الحدود: 0..4 "ليلة هادئة"، 5..11 "صباح الخير"، 12..16 "نهار
  موفّق"، 17..19 "مساء الخير"، 20..23 "مساء طيب".
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["GreetingError", "GREETING_BOUNDS", "greeting_for_hour"]


class GreetingError(ValueError):
    """خطأ تحية الوقت — الرسائل عربية للمستخدم."""


GREETING_BOUNDS = (
    (5, "ليلة هادئة"),
    (12, "صباح الخير"),
    (17, "نهار موفّق"),
    (20, "مساء الخير"),
    (24, "مساء طيب"),
)


def greeting_for_hour(hour: int) -> str:
    """يعيد التحية العربية المناسبة لساعة اليوم.

    أمثلة:
    - 8 تعطي "صباح الخير"، و18 تعطي "مساء الخير"، و0 تعطي "ليلة
      هادئة".

    العقد: الحدود شاملة من الأعلى لكل فترة حسب الجدول؛ والنتيجة
    من التحيات الخمس حصرًا.
    """
    if isinstance(hour, bool) or not isinstance(hour, int):
        raise GreetingError("الساعة يجب أن تكون عددًا صحيحًا")
    if hour < 0 or hour > 23:
        raise GreetingError("الساعة خارج النطاق 0..23، ووصل: " + str(hour))
    for boundary, greeting in GREETING_BOUNDS:
        if hour < boundary:
            return greeting
    return GREETING_BOUNDS[-1][1]
