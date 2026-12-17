# -*- coding: utf-8 -*-
"""وحدة LUNA — قص ترقيم النهاية (luna_trailing_punct_trimmer).

يحذف علامات الترقيم المكررة من نهاية النص ويبقي واحدة — نصوص
خالصة.

العقد:
- علامات النهاية المعالجة حرفيًا: الفاصلة "،" والنقطة "." وال
  استفهام "؟" والتعجب "!".
- سلسلة علامات في النهاية تُقص إلى واحدة: الأخيرة في السلسلة
  هي الباقية (تم.؟! تصير تم!).
- النص بلا علامات نهاية يعود مقتطع الأطراف فقط.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["TrailingPunctError", "TRAILING_MARKS", "trim_trailing_punct"]


class TrailingPunctError(ValueError):
    """خطأ قص الترقيم — الرسائل عربية للمستخدم."""


TRAILING_MARKS = ("،", ".", "؟", "!")


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise TrailingPunctError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def trim_trailing_punct(text: str) -> str:
    """يقص سلسلة علامات النهاية إلى علامة واحدة: الأخيرة.

    أمثلة:
    - "تم!!!" تعطي "تم!"، و"تم.؟!" تعطي "تم!".

    العقد: الباقي من السلسلة هو آخر محرف فيها؛ والاقتطاع قبل
    الفحص.
    """
    _require_text(text)
    stripped = text.strip()
    chars = list(stripped)
    end = len(chars)
    start = end
    while start > 0 and chars[start - 1] in TRAILING_MARKS:
        start -= 1
    run_length = end - start
    if run_length >= 2:
        kept = chars[:start] + [chars[end - 1]]
        return "".join(kept)
    return "".join(chars)
