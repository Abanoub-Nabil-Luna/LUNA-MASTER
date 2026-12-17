# -*- coding: utf-8 -*-
"""وحدة LUNA — تكرار الأحرف العربية (luna_letter_frequency_ar).

يحصي ورود كل حرف عربي في النص مع تجاهل التشكيل والتطويل —
نصوص خالصة.

العقد:
- الحرف العربي: ضمن الأبجدية الثمانية والعشرين حرفًا المكتوبة
  حرفيًا في ثابت ARABIC_LETTERS.
- التشكيل والتطويل والفراغات وغير العربية لا تُحسب.
- النتيجة قاموس الحروف الموجودة فقط بأعدادها، بترتيب أول ورود.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["LetterFrequencyError", "ARABIC_LETTERS", "DIACRITIC_CHARS", "letter_frequency"]


class LetterFrequencyError(ValueError):
    """خطأ تكرار الأحرف — الرسائل عربية للمستخدم."""


ARABIC_LETTERS = "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"

DIACRITIC_CHARS = "ًٌٍَُِّْـ"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise LetterFrequencyError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def letter_frequency(text: str) -> dict:
    """يحصي الأحرف العربية في النص متجاهلًا التشكيل.

    أمثلة:
    - "باب" تعطي {"ب": 2, "ا": 1}، و"بَاب" تعطي التقرير نفسه.

    العقد: التقرير للموجود حصرًا؛ وترتيب أول ورود محفوظ؛
    وحتمية كاملة.
    """
    _require_text(text)
    counts: dict = {}
    for char in text:
        if char in DIACRITIC_CHARS:
            continue
        if char in ARABIC_LETTERS:
            counts[char] = counts.get(char, 0) + 1
    return counts
