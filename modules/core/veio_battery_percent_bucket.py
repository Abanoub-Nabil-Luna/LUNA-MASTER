# -*- coding: utf-8 -*-
"""وحدة VEIO — سلال نسبة البطارية (veio_battery_percent_bucket).

تصنيف حتمي لنسبة البطارية إلى وصف عربي بحدود حرفية — أرقام
خالصة بلا قراءة عتاد.

العقد:
- الحدود الحرفية: 0..15 "حرج"، 16..40 "منخفض"، 41..70 "متوسط"،
  71..100 "جيد".
- النسبة عدد صحيح ضمن 0..100؛ وخارجها أو غير الصحيح مرفوض
  برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا عتاد.
"""

__all__ = ["BatteryBucketError", "BUCKETS", "battery_bucket"]


class BatteryBucketError(ValueError):
    """خطأ سلال البطارية — الرسائل عربية للمستخدم."""


BUCKETS = ("حرج", "منخفض", "متوسط", "جيد")


def battery_bucket(percent: int) -> str:
    """يعيد وصف سلة البطارية للنسبة.

    أمثلة:
    - 15 تعطي "حرج" و16 تعطي "منخفض" و100 تعطي "جيد".

    العقد: الحدود شاملة من الأعلى لكل سلة؛ والنتيجة من الأسماء
    الأربعة حصرًا.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise BatteryBucketError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise BatteryBucketError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))
    if percent <= 15:
        return "حرج"
    if percent <= 40:
        return "منخفض"
    if percent <= 70:
        return "متوسط"
    return "جيد"
