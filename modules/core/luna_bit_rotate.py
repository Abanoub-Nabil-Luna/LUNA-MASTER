"""luna_bit_rotate — تدوير البتات.

تدوير يسار ويمين بعرض ثابت. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rotate_left(value, shift, width):
        "تدوير بتات يسارًا في عرض ثابت."
        value = int(value)
        shift = int(shift)
        width = int(width)
        if width <= 0 or value < 0 or value >= (1 << width):
                raise ValueError("bad value or width")
        shift %= width
        return ((value << shift) | (value >> (width - shift))) & ((1 << width) - 1)


def rotate_right(value, shift, width):
        "تدوير بتات يمينًا."
        value = int(value)
        shift = int(shift)
        width = int(width)
        if width <= 0 or value < 0 or value >= (1 << width):
                raise ValueError("bad value or width")
        shift %= width
        return ((value >> shift) | (value << (width - shift))) & ((1 << width) - 1)


def reverse_bits(value, width):
        "عكس ترتيب البتات في عرض ثابت."
        value = int(value)
        width = int(width)
        if width <= 0 or value < 0 or value >= (1 << width):
                raise ValueError("bad value or width")
        result = 0
        for _ in range(width):
                result = (result << 1) | (value & 1)
                value >>= 1
        return result


def swap_nibbles(value, width):
        "تبديل النيبلات في بايت."
        return rotate_left(int(value), 4, 8)


def bit_mask(width):
        "قناع بعرض محدد (كل الآحاد)."
        width = int(width)
        if width < 0 or width > 64:
                raise ValueError("width must be 0..64")
        return (1 << width) - 1


def lowest_set_bit(value):
        "أدنى بت مضبوط كقيمة."
        value = int(value)
        if value <= 0:
                return 0
        return value & -value


__all__ = [
        "rotate_left", "rotate_right", "reverse_bits",
        "swap_nibbles", "bit_mask", "lowest_set_bit",
]
