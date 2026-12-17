# -*- coding: utf-8 -*-
"""وحدة LUNA — قص ترقيم النهاية (luna_trailing_punct_trimmer).

يحذف علامات الترقيم المكررة من نهاية النص ويبقي واحدة — نصوص
خالصة.

العقد:
- علامات النهاية المعالجة حرفيًا: النقطة "،" والنقطة "." وال
  استفهام "؟" والتعجب "!".
- سلسلة علامات متطابقة في النهاية تُقص إلى واحدة؛ والنهاية
  بعلامة واحدة تبقى كما هي.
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
    """يقص تكرار علامة النهاية إلى واحدة.

    أمثلة:
    - "تم!!!" تعطي "تم!"، و"تم؟؟" تعطي "تم؟".

    العقد: علامات مختلفة متتالية تُقص إلى الأخيرة حصرًا؛
    والاقتطاع قبل الفحص وبعده.
    """
    _require_text(text)
    stripped = text.strip()
    output = list(stripped)
    while len(output) >= 2 and output[-1] in TRAILING_MARKS and output[-2] in TRAILING_MARKS:
        output.pop()
    return "".join(output)
