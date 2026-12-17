# -*- coding: utf-8 -*-
"""وحدة LUNA — تقليل الفراغات المزدوجة (luna_double_space_reducer).

يطوي أي تتابع من فراغين أو أكثر إلى فراغ واحد — نصوص خالصة،
دون مساس بالمحارف الأخرى.

العقد:
- أي تتابع مسافات " " بطول ≥ 2 يطوى إلى مسافة واحدة.
- الجدولة "\t" والأسطر الجديدة "\n" و"\r" لا تُمس إطلاقًا.
- النص غير النصي مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DoubleSpaceError", "reduce_double_spaces", "has_double_space"]


class DoubleSpaceError(ValueError):
    """خطأ تقليل الفراغات — الرسائل عربية للمستخدم."""


def _require_text(text) -> None:
    """يفرض نصًا."""
    if not isinstance(text, str):
        raise DoubleSpaceError("النص يجب أن يكون نصًا، ووصل: " + type(text).__name__)


def reduce_double_spaces(text: str) -> str:
    """يطوي تتابعات المسافات إلى مسافة واحدة.

    أمثلة:
    - "أ   ب" تعطي "أ ب"، و"\t\t" تبقى "\t\t".

    العقد: حتمية تمامًا؛ والمحارف غير المسافة لا تُمس.
    """
    _require_text(text)
    output: list = []
    space_run = 0
    for char in text:
        if char == " ":
            space_run += 1
            continue
        if space_run > 0:
            output.append(" ")
            space_run = 0
        output.append(char)
    if space_run > 0:
        output.append(" ")
    return "".join(output)


def has_double_space(text: str) -> bool:
    """يفحص وجود مسافتين متتاليتين.

    أمثلة:
    - "أ  ب" تعطي True و"أ ب" تعطي False.

    العقد: فحص حتمي نصي خالص.
    """
    _require_text(text)
    for index in range(len(text) - 1):
        if text[index] == " " and text[index + 1] == " ":
            return True
    return False
