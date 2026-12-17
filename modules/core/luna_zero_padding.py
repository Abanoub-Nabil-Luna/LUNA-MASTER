# -*- coding: utf-8 -*-
"""وحدة LUNA — حشو الأرقام بالأصفار (luna_zero_padding).

يوحّد عرض النصوص الرقمية بحشو أصفار يسارًا حتى عرض صريح — نصوص
خالصة.

العقد:
- المدخل نص أرقام فقط (0..9) غير فارغ؛ وغير ذلك مرفوض برسالة
  عربية.
- العرض عدد صحيح ضمن 1..8؛ وخارجه مرفوض برسالة تذكر النطاق.
- النص الأطول من العرض مرفوض (لا قص أبدًا)؛ والنص بطول العرض
  يعود كما هو.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ZeroPaddingError", "MIN_WIDTH", "MAX_WIDTH", "pad_number"]


class ZeroPaddingError(ValueError):
    """خطأ حشو الأصفار — الرسائل عربية للمستخدم."""


MIN_WIDTH = 1
MAX_WIDTH = 8


def _require_digits(value) -> None:
    """يفرض نص أرقام غير فارغ."""
    if not isinstance(value, str):
        raise ZeroPaddingError("القيمة يجب أن تكون نصًا، ووصل: " + type(value).__name__)
    if value == "":
        raise ZeroPaddingError("القيمة لا يمكن أن تكون فارغة")
    for char in value:
        if char not in "0123456789":
            raise ZeroPaddingError("القيمة يجب أن تكون أرقامًا فقط، ووصل: " + repr(value))


def pad_number(value: str, width: int) -> str:
    """يحشو نصًا رقميًا بأصفار يسارًا حتى العرض المطلوب.

    أمثلة:
    - ("7", 3) تعطي "007"، و("42", 2) تعطي "42".

    العقد: لا قص أبدًا؛ والنص الأطول من العرض رفض صريح.
    """
    _require_digits(value)
    if isinstance(width, bool) or not isinstance(width, int):
        raise ZeroPaddingError("العرض يجب أن يكون عددًا صحيحًا")
    if width < MIN_WIDTH or width > MAX_WIDTH:
        raise ZeroPaddingError("العرض خارج النطاق 1..8، ووصل: " + str(width))
    if len(value) > width:
        raise ZeroPaddingError(
            "طول القيمة يتجاوز العرض المطلوب: " + str(len(value)) + " > " + str(width)
        )
    return value.zfill(width)
