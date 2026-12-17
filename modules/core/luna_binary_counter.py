"""luna_binary_counter — عدّادات ثنائية وبتية.

عمليات بت مفيدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def to_binary_padded(value, width=8):
        "ثنائي بحشو أصفار."
        value = int(value)
        width = int(width)
        if value < 0:
                raise ValueError("negative unsupported")
        if width <= 0:
                raise ValueError("width must be positive")
        text = format(value, "b")
        if len(text) > width:
                raise ValueError("value exceeds width")
        return text.zfill(width)


def from_binary_padded(text):
        "ثنائي نصي إلى عدد."
        text = str(text).strip()
        if not text or any(ch not in "01" for ch in text):
                raise ValueError("invalid binary text")
        return int(text, 2)


def toggle_bit(value, position):
        "يقلب بتًا بموضع 0 من اليمين."
        value = int(value)
        position = int(position)
        if position < 0:
                raise ValueError("negative position")
        return value ^ (1 << position)


def set_bit(value, position, bit_value):
        "يضبط بتًا لقيمة معينة."
        value = int(value)
        position = int(position)
        if position < 0:
                raise ValueError("negative position")
        if bit_value:
                return value | (1 << position)
        return value & ~(1 << position)


def get_bit(value, position):
        "يقرأ بتًا."
        position = int(position)
        if position < 0:
                raise ValueError("negative position")
        return (int(value) >> position) & 1


def popcount(value):
        "عدد البتات الواحدة."
        value = int(value)
        if value < 0:
                raise ValueError("negative unsupported")
        return bin(value).count("1")


def next_power_of_two(value):
        "أصغر قوة اثنين ≥ القيمة."
        value = int(value)
        if value < 0:
                raise ValueError("negative unsupported")
        if value == 0:
                return 1
        return 1 << (value - 1).bit_length()


def is_power_of_two(value):
        "فحص قوة اثنين."
        value = int(value)
        return value > 0 and (value & (value - 1)) == 0


def count_leading_zeros(value, width=8):
        "أصفار بادئة في عرض ثابت."
        text = to_binary_padded(value, width)
        return len(text) - len(text.lstrip("0"))


__all__ = [
        "to_binary_padded", "from_binary_padded", "toggle_bit",
        "set_bit", "get_bit", "popcount", "next_power_of_two",
        "is_power_of_two", "count_leading_zeros",
]
