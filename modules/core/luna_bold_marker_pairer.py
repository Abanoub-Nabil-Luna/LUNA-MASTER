# -*- coding: utf-8 -*-
"""وحدة LUNA — إقران علامات العريض (luna_bold_marker_pairer).

يفحص توازن علامات العريض "**" ويستخرج المقاطع العريضة —
نصوص خالصة بلا محلل Markdown كامل.

العقد:
- التوازن: عدد ورود العلامة زوجي يعني متوازنًا؛ والأعوج (زوجي
  ناقص) يُكشف بلا استثناء.
- الاستخراج: يقسم على العلامة ويأخذ المواضع الفردية؛ والنص
  الأعوج مرفوض في الاستخراج برسالة عربية.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["BoldPairerError", "BOLD_MARKER", "has_balanced_bold", "extract_bold_segments"]


class BoldPairerError(ValueError):
    """خطأ إقران العلامات — الرسائل عربية للمستخدم."""


BOLD_MARKER = "**"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise BoldPairerError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def has_balanced_bold(text: str) -> bool:
    """يفحص توازن علامات العريض.

    أمثلة:
    - "**عريض**" متوازن، و"**عريض" أعوج.

    العقد: عدد الورود الزوجي متوازن؛ والصفر متوازن بالاصطلاح.
    """
    _require_text(text)
    if BOLD_MARKER == "":
        return True
    return text.count(BOLD_MARKER) % 2 == 0


def extract_bold_segments(text: str) -> list:
    """يستخرج المقاطع العريضة من نص متوازن.

    أمثلة:
    - "**أ** و**ب**" تعطي ["أ", "ب"].

    العقد: النص الأعوج مرفوض؛ والمقاطع بترتيب ورودها.
    """
    _require_text(text)
    if not has_balanced_bold(text):
        raise BoldPairerError("علامات العريض غير متوازنة في النص")
    if BOLD_MARKER == "":
        return []
    parts = text.split(BOLD_MARKER)
    return [parts[index] for index in range(1, len(parts), 2)]
