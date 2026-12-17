# -*- coding: utf-8 -*-
"""وحدة VEIO — مقاطع شريط التخزين (veio_storage_bar_segments).

يترجم نسبة امتلاء التخزين إلى عدد مقاطع ممتلئة من عشرة، حتميًا.

العقد:
- المجموع عشرة مقاطع حصرًا؛ والامتلاء بالقص نحو الأسفل.
- النسبة 0.0 إلى 1.0 حصرًا؛ وخارجها مرفوض برسالة عربية.
- القيم الحدية تعطي 0 و10 حصرًا.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قراءة قرص.
"""

__all__ = ["StorageSegmentsError", "TOTAL_SEGMENTS", "storage_bar_segments"]

TOTAL_SEGMENTS = 10


class StorageSegmentsError(ValueError):
    """خطأ مقاطع التخزين — الرسائل عربية للمستخدم."""


def storage_bar_segments(used_ratio):
    """يعيد عدد المقاطع الممتلئة من عشرة لنسبة امتلاء.

    أمثلة:
    - 0.5 تعطي 5، و0.45 تعطي 4 بالقص، و1.0 تعطي 10، و0.99
      تعطي 9.

    العقد: النتيجة عدد صحيح من 0 إلى 10 حصرًا.
    """
    if isinstance(used_ratio, bool) or not isinstance(used_ratio, (int, float)):
        raise StorageSegmentsError("النسبة يجب أن تكون عددًا")
    if used_ratio < 0 or used_ratio > 1:
        raise StorageSegmentsError("النسبة خارج المدى من 0 إلى 1")
    filled = int(used_ratio * TOTAL_SEGMENTS)
    if filled > TOTAL_SEGMENTS:
        filled = TOTAL_SEGMENTS
    return filled
