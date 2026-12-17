"""luna_hamming_weight — وزن هامينغ.

عدد الآحاد في التمثيل الثنائي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hamming_weight(value):
        "عدد البتات المضبوطة."
        value = int(value)
        if value < 0:
                raise ValueError("value must be non-negative")
        return bin(value).count("1")


def hamming_weight_swar(value):
        "نفس العد بخوارزمية SWAR."
        value = int(value)
        if value < 0:
                raise ValueError("value must be non-negative")
        count = 0
        while value:
                value &= value - 1
                count += 1
        return count


def bits_between(value, left, right):
        "عدد الآحاد بين موضعين شاملين."
        value = int(value)
        left = int(left)
        right = int(right)
        if value < 0 or left < 0 or right < left:
                raise ValueError("bad input")
        mask = ((1 << (right - left + 1)) - 1) << left
        return bin(value & mask).count("1")


def is_power_of_two(value):
        "هل العدد قوة اثنين؟"
        value = int(value)
        return value > 0 and value & (value - 1) == 0


def next_power_of_two(value):
        "أصغر قوة اثنين ≥ العدد."
        value = int(value)
        if value <= 0:
                raise ValueError("value must be positive")
        result = 1
        while result < value:
                result <<= 1
        return result


def weights_of(values):
        "أوزان قائمة أعداد."
        return [hamming_weight(v) for v in values]


__all__ = [
        "hamming_weight", "hamming_weight_swar", "bits_between",
        "is_power_of_two", "next_power_of_two", "weights_of",
]
