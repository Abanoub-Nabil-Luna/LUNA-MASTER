# -*- coding: utf-8 -*-
"""وحدة VEIO — قواعد لون نقطة الحالة (veio_status_dot_color_rules).

جدول حتمي من حالة النظام إلى لون نقطة العرض، مع سقوط آمن إلى
الرمادي للحالة غير المعروفة — نصوص خالصة.

العقد:
- الحالات المدعومة حرفيًا: ok وwarn وerror وoff وbusy.
- الألوان العربية: أخضر/أصفر/أحمر/رمادي/أزرق بالترتيب نفسه.
- غير المعروف يسقط إلى "رمادي" دون رفع خطأ؛ والنص غير النصي
  مرفوض برسالة عربية.
- المطابقة بعد الاقتطاع وتحويل الحالة إلى صغيرة.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["StatusDotError", "STATUS_COLORS", "FALLBACK_COLOR", "color_for_status"]


class StatusDotError(ValueError):
    """خطأ لون نقطة الحالة — الرسائل عربية للمستخدم."""


FALLBACK_COLOR = "رمادي"

STATUS_COLORS: Dict[str, str] = {
    "ok": "أخضر",
    "warn": "أصفر",
    "error": "أحمر",
    "off": "رمادي",
    "busy": "أزرق",
}


def color_for_status(status: str) -> str:
    """يعيد اسم لون النقطة للحالة أو الرمادي لغير المعروف.

    أمثلة:
    - "ok" تعطي "أخضر"، و"mystery" تعطي "رمادي".

    العقد: النتيجة من الألوان الخمسة حصرًا؛ وحتمية في كل استدعاء.
    """
    if not isinstance(status, str):
        raise StatusDotError("الحالة يجب أن تكون نصًا، ووصل: " + type(status).__name__)
    lowered = status.strip().lower()
    return STATUS_COLORS.get(lowered, FALLBACK_COLOR)
