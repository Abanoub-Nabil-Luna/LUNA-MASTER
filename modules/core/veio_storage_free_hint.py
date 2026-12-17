# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم المساحة الحرة (veio_storage_free_hint).

يترجم بايتات المساحة الحرة إلى وسم عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: حرج ومنخفض ومقبول وجيد.
- الحدود: أقل من 1 جيغابايت حرجًا، وأقل من 5 منخفضًا، وأقل
  من 20 مقبولًا، وما فوق جيد.
- المدخل عدد صحيح غير سالب بالبايت؛ وغير ذلك مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قراءة قرص.
"""

__all__ = ["StorageHintError", "STORAGE_HINTS", "storage_free_hint"]

STORAGE_HINTS = ("حرج", "منخفض", "مقبول", "جيد")

_GIB = 1073741824


class StorageHintError(ValueError):
    """خطأ وسم المساحة — الرسائل عربية للمستخدم."""


def storage_free_hint(free_bytes):
    """يعيد وسم المساحة الحرة من حجم بالبايت.

    أمثلة:
    - 0 تعطي "حرج"، و2 * _GIB تعطي "منخفض"، و10 * _GIB تعطي
      "مقبول"، و50 * _GIB تعطي "جيد".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(free_bytes, bool) or not isinstance(free_bytes, int):
        raise StorageHintError("الحجم يجب أن يكون عددًا صحيحًا بالبايت")
    if free_bytes < 0:
        raise StorageHintError("الحجم يجب أن يكون غير سالب")
    if free_bytes < _GIB:
        return STORAGE_HINTS[0]
    if free_bytes < 5 * _GIB:
        return STORAGE_HINTS[1]
    if free_bytes < 20 * _GIB:
        return STORAGE_HINTS[2]
    return STORAGE_HINTS[3]
