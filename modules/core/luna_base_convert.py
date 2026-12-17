"""luna_base_convert — تحويل القواعد.

تحويل بين قواعد الأعداد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def to_base(value, base):
        "يمثل عددًا صحيحًا في قاعدة معينة."
        value = int(value)
        base = int(base)
        if not 2 <= base <= 36:
                raise ValueError("base must be 2..36")
        if value == 0:
                return "0"
        negative = value < 0
        value = abs(value)
        digits = []
        while value:
                value, rem = divmod(value, base)
                digits.append(DIGITS[rem])
        text = "".join(reversed(digits))
        return "-" + text if negative else text


def from_base(text, base):
        "يقرأ عددًا من قاعدة معينة."
        text = str(text).strip().lower()
        base = int(base)
        if not 2 <= base <= 36:
                raise ValueError("base must be 2..36")
        negative = text.startswith("-")
        if negative:
                text = text[1:]
        if not text:
                raise ValueError("empty digits")
        result = 0
        for ch in text:
                index = DIGITS.find(ch)
                if index < 0 or index >= base:
                        raise ValueError("bad digit " + ch)
                result = result * base + index
        return -result if negative else result


def convert(value, from_base_, to_base_):
        "تحويل مباشر بين قاعدتين."
        return to_base(from_base(value, from_base_), to_base_)


def to_binary_octal_hex(value):
        "يمثل العدد في القواعد 2 و8 و16."
        return {
                "bin": to_base(value, 2),
                "oct": to_base(value, 8),
                "hex": to_base(value, 16),
        }


def digit_sum_in_base(value, base):
        "مجموع الأرقام في قاعدة معينة."
        text = to_base(value, base)
        return sum(DIGITS.index(ch) for ch in text.lstrip("-"))


__all__ = [
        "to_base", "from_base", "convert", "to_binary_octal_hex",
        "digit_sum_in_base", "DIGITS",
]
