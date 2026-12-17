# -*- coding: utf-8 -*-
"""وحدة LUNA — جدول الأرقام الرومانية (luna_roman_numeral_table).

جدول حرفي من 1..20 إلى أرقامه الرومانية — نصوص خالصة بلا خوارزمية
تحويل.

العقد:
- المدعوم 1..20 من الجدول حصرًا؛ وخارجه مرفوض برسالة تذكر النطاق.
- القيم من I حتى XX مكتوبة حرفيًا في الثابت.
- is_supported يفحص دون رفع خطأ.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["RomanTableError", "ROMAN_NUMERALS", "roman_numeral", "is_supported_roman"]


class RomanTableError(ValueError):
    """خطأ جدول الروماني — الرسائل عربية للمستخدم."""


ROMAN_NUMERALS = {
    1: "I", 2: "II", 3: "III", 4: "IV", 5: "V",
    6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X",
    11: "XI", 12: "XII", 13: "XIII", 14: "XIV", 15: "XV",
    16: "XVI", 17: "XVII", 18: "XVIII", 19: "XIX", 20: "XX",
}


def _require_number(number) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(number, bool) or not isinstance(number, int):
        raise RomanTableError("الرقم يجب أن يكون عددًا صحيحًا")


def is_supported_roman(number: int) -> bool:
    """يفحص أن الرقم ضمن الجدول 1..20.

    أمثلة:
    - 14 مدعوم، و21 غير مدعوم.

    العقد: الفحص المطابق للجدول؛ وحتمي كامل.
    """
    _require_number(number)
    return number in ROMAN_NUMERALS


def roman_numeral(number: int) -> str:
    """يعيد الرقم الروماني من الجدول.

    أمثلة:
    - 4 تعطي "IV"، و14 تعطي "XIV"، و20 تعطي "XX".

    العقد: خارج 1..20 رفض صريح برسالة عربية.
    """
    _require_number(number)
    if not is_supported_roman(number):
        raise RomanTableError("الرقم خارج النطاق المدعوم 1..20، ووصل: " + str(number))
    return ROMAN_NUMERALS[number]
