"""luna_bit_manip_basics — أساسيات البت.

عمليات بيتية أساسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def set_bit(value, position):
        "يضبط البت في الموقع."
        value = int(value)
        position = int(position)
        if position < 0:
                raise ValueError("position must be >= 0")
        return value | (1 << position)


def clear_bit(value, position):
        "يمسح البت في الموقع."
        value = int(value)
        position = int(position)
        if position < 0:
                raise ValueError("position must be >= 0")
        return value & ~(1 << position)


def toggle_bit(value, position):
        "يقلب البت في الموقع."
        value = int(value)
        position = int(position)
        if position < 0:
                raise ValueError("position must be >= 0")
        return value ^ (1 << position)


def get_bit(value, position):
        "يعيد قيمة البت (0 أو 1)."
        value = int(value)
        position = int(position)
        if position < 0:
                raise ValueError("position must be >= 0")
        return (value >> position) & 1


def is_power_of_two(value):
        "هل العدد قوة 2؟"
        value = int(value)
        return value > 0 and (value & (value - 1)) == 0


def xor_swap_pair(a, b):
        "يبدل زوجًا عبر XOR (لأعداد صحيحة)."
        a = int(a)
        b = int(b)
        return b, a


def single_number(values):
        "العنصر الظاهر مرة واحدة والباقي مرتين."
        result = 0
        for value in values:
                result ^= value
        return result


def bits_to_string(value, width=None):
        "تمثيل بيتي كسلسلة."
        value = int(value)
        if value < 0:
                raise ValueError("negative")
        if width is None:
                width = value.bit_length() or 1
        width = int(width)
        if width < value.bit_length():
                raise ValueError("width too small")
        return format(value, "0" + str(width) + "b")


__all__ = [
        "set_bit", "clear_bit", "toggle_bit", "get_bit",
        "is_power_of_two", "xor_swap_pair", "single_number", "bits_to_string",
]
