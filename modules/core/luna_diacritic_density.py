# -*- coding: utf-8 -*-
"""وحدة LUNA — كثافة التشكيل (luna_diacritic_density).

يعدّ الحركات الثماني الشائعة ويقيس كثافتها في النص العربي —
نصوص خالصة بلا تحليل صرفي.

العقد:
- الحركات الثماني المكتوبة حرفيًا: الفتحة والتنوين والضمة
  والضمتنوين والكسرة والكسرتنوين والشدة والسكون.
- الكثافة = عدد الحركات ÷ الطول الكلي، مقرّبة إلى 3 منازل؛
  والنص الفارغ كثافته 0.0 بالاصطلاح الموثق.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DiacriticDensityError", "DIACRITICS", "diacritic_count", "diacritic_density"]


class DiacriticDensityError(ValueError):
    """خطأ كثافة التشكيل — الرسائل عربية للمستخدم."""


DIACRITICS = ("َ", "ً", "ُ", "ٌ", "ِ", "ٍ", "ّ", "ْ")


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise DiacriticDensityError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def diacritic_count(text: str) -> int:
    """يعدّ محارف التشكيل في النص.

    أمثلة:
    - "كَتَابَ" تعطي 3، و"كتاب" تعطي 0.

    العقد: العد من الجدول الثماني حصرًا؛ وحتمية كاملة.
    """
    _require_text(text)
    total = 0
    for char in text:
        if char in DIACRITICS:
            total += 1
    return total


def diacritic_density(text: str) -> float:
    """يعيد كثافة التشكيل مقربة إلى 3 منازل.

    أمثلة:
    - "كَتاب" تعطي 0.2 (حركة واحدة من 5 محارف).

    العقد: النص الفارغ 0.0؛ والتقريب إلى 3 منازل دائمًا.
    """
    _require_text(text)
    if text == "":
        return 0.0
    total = diacritic_count(text)
    return round(total / len(text), 3)
