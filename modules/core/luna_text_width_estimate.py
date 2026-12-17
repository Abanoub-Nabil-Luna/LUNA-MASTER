# -*- coding: utf-8 -*-
"""وحدة LUNA — تقدير عرض النص (luna_text_width_estimate).

يقدّر عرض نص بوحدات خلية موحدة: المحارف عريضة (CJK) وحدان،
والباقي وحدة — تقدير حتمي بلا قياس خطوط.

العقد:
- المحرف عريض: ترتيبه ≥ 0x2E80 (بلوكات CJK وما بعدها)؛ وقيمة
  العرض 2 له، و1 لغيره.
- المجموع = مجموع قيم المحارف؛ والنص الفارغ عرضه 0.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا قياس خطوط.
"""

__all__ = ["WidthEstimateError", "WIDE_THRESHOLD", "WIDE_WEIGHT", "estimate_width"]


class WidthEstimateError(ValueError):
    """خطأ تقدير العرض — الرسائل عربية للمستخدم."""


WIDE_THRESHOLD = 0x2E80
WIDE_WEIGHT = 2


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise WidthEstimateError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def estimate_width(text: str) -> int:
    """يقدّر عرض النص بوحدات الخلية.

    أمثلة:
    - "أب" تعطي 2، و"中文" تعطي 4، والنص المختلط يجمع.

    العقد: حتمي كامل؛ والعربية واللاتينية وحدة لكل محرف.
    """
    _require_text(text)
    total = 0
    for char in text:
        if ord(char) >= WIDE_THRESHOLD:
            total += WIDE_WEIGHT
        else:
            total += 1
    return total
