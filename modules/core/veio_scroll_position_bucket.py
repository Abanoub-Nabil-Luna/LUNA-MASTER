# -*- coding: utf-8 -*-
"""وحدة VEIO — سلال موضع التمرير (veio_scroll_position_bucket).

يصنّف موضع التمرير إلى أعلى أو وسط أو أسفل بحسب نسبة صريحة —
أرقام خالصة بلا واجهات.

العقد:
- الموضع نسبة من 0.0 (القمة) إلى 1.0 (القاع) شاملة الحدين.
- الحدود الحرفية: ≤ 0.1 "أعلى"، و≥ 0.9 "أسفل"، وما بينهما "وسط".
- النسبة ضمن 0..1؛ وخارجها أو غير العدد مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ScrollBucketError", "TOP_EDGE", "BOTTOM_EDGE", "scroll_bucket"]


class ScrollBucketError(ValueError):
    """خطأ سلال التمرير — الرسائل عربية للمستخدم."""


TOP_EDGE = 0.1
BOTTOM_EDGE = 0.9


def scroll_bucket(position: float) -> str:
    """يعيد سلة موضع التمرير.

    أمثلة:
    - 0.0 و0.05 تعطي "أعلى"، و0.5 تعطي "وسط"، و0.95 و1.0 تعطي
      "أسفل".

    العقد: الحدود شاملة؛ والنتيجة من الأسماء الثلاثة حصرًا.
    """
    if isinstance(position, bool) or not isinstance(position, (int, float)):
        raise ScrollBucketError("الموضع يجب أن يكون عددًا بين 0 و1")
    if position < 0 or position > 1:
        raise ScrollBucketError("الموضع يجب أن يكون بين 0.0 و1.0، ووصل: " + str(position))
    if position <= TOP_EDGE:
        return "أعلى"
    if position >= BOTTOM_EDGE:
        return "أسفل"
    return "وسط"
