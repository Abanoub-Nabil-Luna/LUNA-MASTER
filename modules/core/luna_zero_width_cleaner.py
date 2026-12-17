# -*- coding: utf-8 -*-
"""وحدة LUNA — منظف المحارف صفرية العرض (luna_zero_width_cleaner).

يكشف ويحذف محارف التخفي صفرية العرض الشائعة (ZWSP وZWNJ وZWJ
وLRM وRLM) من النص — نصوص خالصة.

العقد:
- المحارف الخمسة مكتوبة بترميزها الرقمي الموثق في ثابت
  ZERO_WIDTH_CHARS.
- has_zero_width يكشف وجودها؛ وstrip_zero_width يحذفها ويبقي
  كل ما عداها حرفيًا.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ZeroWidthError", "ZERO_WIDTH_CHARS", "has_zero_width", "strip_zero_width"]


class ZeroWidthError(ValueError):
    """خطأ منظف العرض الصفري — الرسائل عربية للمستخدم."""


ZWSP = "\u200b"
ZWNJ = "\u200c"
ZWJ = "\u200d"
LRM = "\u200e"
RLM = "\u200f"

ZERO_WIDTH_CHARS = (ZWSP, ZWNJ, ZWJ, LRM, RLM)


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise ZeroWidthError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def has_zero_width(text: str) -> bool:
    """يكشف وجود محرف صفرية العرض في النص.

    أمثلة:
    - "أ​ب" تعطي True، و"أب" تعطي False.

    العقد: الكشف من الثابت الخماسي حصرًا؛ وحتمية كاملة.
    """
    _require_text(text)
    for char in text:
        if char in ZERO_WIDTH_CHARS:
            return True
    return False


def strip_zero_width(text: str) -> str:
    """يحذف محارف العرض الصفري ويبقي كل ما عداها.

    أمثلة:
    - "أ​ب" تعطي "أب".

    العقد: حذف دون طي ولا إعادة ترتيب؛ وترتيب الباقي محفوظ.
    """
    _require_text(text)
    output: list = []
    for char in text:
        if char in ZERO_WIDTH_CHARS:
            continue
        output.append(char)
    return "".join(output)
