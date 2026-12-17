"""luna_string_to_int — تحويل النص لعدد.

atoi مع حدود ومعالجة أخطاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def string_to_int(text):
        "يحوّل نصًا لعدد مثل atoi مع الاقتصاط والحدود."
        text = str(text)
        index = 0
        size = len(text)
        while index < size and text[index] == " ":
                index += 1
        sign = 1
        if index < size and text[index] in "+-":
                if text[index] == "-":
                        sign = -1
                index += 1
        digits = []
        while index < size and text[index].isdigit():
                digits.append(text[index])
                index += 1
        if not digits:
                return 0
        value = sign * int("".join(digits))
        limit = 2 ** 31 - 1
        floor = -2 ** 31
        return max(floor, min(limit, value))


def safe_int(text, default=None):
        "تحويل آمن يعيد قيمة افتراضية عند الفشل."
        try:
                return int(str(text).strip())
        except (ValueError, TypeError):
                return default


def is_integer_text(text):
        "هل النص عددًا صحيحًا (مع إشارة اختيارية)؟"
        text = str(text).strip()
        if not text:
                return False
        if text[0] in "+-":
                text = text[1:]
        return text.isdigit()


def parse_int_strict(text):
        "تحويل صارم يرمي استثناء مع رسالة واضحة."
        text = str(text).strip()
        if not is_integer_text(text):
                raise ValueError("not an integer: " + str(text))
        return int(text)


def clamp_int(value, low, high):
        "يحدّ العدد بين حدين."
        value = int(value)
        low = int(low)
        high = int(high)
        if low > high:
                raise ValueError("low exceeds high")
        return max(low, min(high, value))


__all__ = [
        "string_to_int", "safe_int", "is_integer_text",
        "parse_int_strict", "clamp_int",
]
