# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم حجم الذاكرة المؤقتة (veio_cache_size_label).

يقارن حجم ذاكرة مؤقتة بحد أقصى ويعيد وسمًا عربيًا، حتميًا.

العقد:
- الأوسمة الثلاثة حصرًا: داخل الحد وقريب من الحد وفوق الحد.
- القرب حتى 10% من الحد مع البقاء داخله قريب من الحد.
- الحد عدد صحيح موجب والحجم عدد صحيح غير سالب؛ وخلافهما مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قراءة قرص.
"""

__all__ = ["CacheLabelError", "CACHE_LABELS", "cache_size_label"]

_NEAR_RATIO = 0.10


class CacheLabelError(ValueError):
    """خطأ وسم الذاكرة — الرسائل عربية للمستخدم."""


def cache_size_label(size_bytes, limit_bytes):
    """يعيد وسم الحجم بالنسبة للحد.

    أمثلة:
    - (50, 100) تعطي "داخل الحد"، و(95, 100) تعطي "قريب من
      الحد"، و(150, 100) تعطي "فوق الحد".

    العقد: النتيجة من الأوسمة الثلاثة حصرًا؛ والحد الموجب مفروض.
    """
    if isinstance(size_bytes, bool) or not isinstance(size_bytes, int):
        raise CacheLabelError("الحجم يجب أن يكون عددًا صحيحًا")
    if isinstance(limit_bytes, bool) or not isinstance(limit_bytes, int) or limit_bytes <= 0:
        raise CacheLabelError("الحد يجب أن يكون عددًا صحيحًا موجبًا")
    if size_bytes < 0:
        raise CacheLabelError("الحجم يجب أن يكون غير سالب")
    if size_bytes > limit_bytes:
        return "فوق الحد"
    if size_bytes >= limit_bytes * (1 - _NEAR_RATIO):
        return "قريب من الحد"
    return "داخل الحد"
