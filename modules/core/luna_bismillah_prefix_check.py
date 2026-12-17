# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص بدء البسملة (luna_bismillah_prefix_check).

يفحص إن كان النص يبدأ بالبسملة المعتمدة نصًا حرفيًا واحدًا، مع
اقتطاع الفراغات — نصوص خالصة.

العقد:
- البسملة المعتمدة نص ثابت واحد في BISMILLAH_TEXT، والمطابقة
  على بداية النص بعد اقتطاع فراغات الطرفين.
- starts_with_bismillah منطقية؛ وstrip_bismillah يزيلها من
  البداية إن وُجدت ويقتطع ما بعدها من فراغ.
- نص أقصر من البسملة يعطي False دون خطأ؛ وغير النص مرفوض.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["BismillahError", "BISMILLAH_TEXT", "starts_with_bismillah", "strip_bismillah"]


class BismillahError(ValueError):
    """خطأ فحص البسملة — الرسائل عربية للمستخدم."""


BISMILLAH_TEXT = "بسم الله الرحمن الرحيم"


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise BismillahError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def starts_with_bismillah(text: str) -> bool:
    """يفحص بدء النص بالبسملة المعتمدة.

    أمثلة:
    - "بسم الله الرحمن الرحيم ..." تعطي True، و"الحمد لله" تعطي
      False.

    العقد: مطابقة بداية حرفية بعد الاقتطاع؛ وحتمية كاملة.
    """
    _require_text(text)
    return text.strip().startswith(BISMILLAH_TEXT)


def strip_bismillah(text: str) -> str:
    """يزيل البسملة من بداية النص إن وُجدت.

    أمثلة:
    - "بسم الله الرحمن الرحيم المحتوى" تعطي "المحتوى".

    العقد: الإزالة من البداية حصرًا؛ وغيابها يعيد النص مقتطع
    الأطراف.
    """
    _require_text(text)
    stripped = text.strip()
    if stripped.startswith(BISMILLAH_TEXT):
        remainder = stripped[len(BISMILLAH_TEXT):]
        return remainder.strip()
    return stripped
