# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص كثافة التشكيل (luna_diacritic_heavy_check).

يقرر هل النص العربي مشكول تشكيلًا كثيفًا، حتميًا.

العقد:
- الكثافة = عدد علامات التشكيل مقسومًا على عدد الحروف
  العربية؛ والكثيف فوق النصف حصرًا.
- علامات التشكيل من الفتحة إلى السكون وألف المد الصغيرة.
- النص بلا حروف عربية يعطي false لا خطأ.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["DiacriticCheckError", "is_diacritic_heavy"]


class DiacriticCheckError(ValueError):
    """خطأ فحص التشكيل — الرسائل عربية للمستخدم."""


def is_diacritic_heavy(text):
    """يعيد true إن تجاوزت كثافة التشكيل النصف.

    أمثلة:
    - "مُحَمَّد" تعطي true، و"مرحبا" تعطي false، و"hello"
      تعطي false.

    العقد: النتيجة منطقية حصرًا؛ ولا حروف عربية يعني false.
    """
    if not isinstance(text, str):
        raise DiacriticCheckError("المدخل يجب أن يكون نصًا")
    letters = 0
    marks = 0
    for ch in text:
        code = ord(ch)
        if 0x0621 <= code <= 0x064A:
            letters += 1
        elif 0x064B <= code <= 0x0652 or code == 0x0670:
            marks += 1
    if letters == 0:
        return False
    return marks * 2 > letters
