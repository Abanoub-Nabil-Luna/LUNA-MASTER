# -*- coding: utf-8 -*-
"""وحدة LUNA — عدّ الجمل العربية (luna_sentence_count_ar).

يعدّ الجمل حسب محارف النهاية العربية "؟" و"!" والنقطة "." مع
تجاهل المقاطع الفارغة — نصوص خالصة.

العقد:
- محارف النهاية: "؟" و"!" و"." فقط؛ وكل محرف نهاية يغلق جملة
  إن سبقه محتوى غير فراغ.
- النص بلا محرف نهاية لكن بمحتوى يُعد جملة واحدة؛ والنص الفارغ
  أو المحارف المجردة يعدّ صفرًا.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["SentenceCountError", "TERMINATORS", "count_sentences"]


class SentenceCountError(ValueError):
    """خطأ عدّ الجمل — الرسائل عربية للمستخدم."""


TERMINATORS = ("؟", "!", ".")


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise SentenceCountError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def count_sentences(text: str) -> int:
    """يعدّ الجمل في النص العربي.

    أمثلة:
    - "أ. ب؟ ج!" تعطي 3، و"سطر بدون نهاية" تعطي 1، و"..." تعطي 0.

    العقد: الجملة تحتاج محتوى غير فراغ؛ وحدّية تمامًا.
    """
    _require_text(text)
    count = 0
    buffer: list = []
    for char in text:
        if char in TERMINATORS:
            if any(part.strip() != "" for part in buffer):
                count += 1
            buffer = []
            continue
        buffer.append(char)
    if any(part.strip() != "" for part in buffer):
        count += 1
    return count
