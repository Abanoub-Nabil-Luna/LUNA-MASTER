"""luna_bitmap_set — مجموعة نقطية.

مجموعة أعداد صحيحة سالبة عبر بايتات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class BitmapSet:
        "مجموعة نقطية لأعداد غير سالبة بسعة قصوى."

        def __init__(self, max_value):
                if max_value < 0:
                        raise ValueError("max_value must be >= 0")
                self.max_value = int(max_value)
                self.bits = bytearray((self.max_value // 8) + 1)

        def _check(self, value):
                value = int(value)
                if value < 0 or value > self.max_value:
                        raise ValueError("value out of range")
                return value

        def add(self, value):
                "يضيف قيمة."
                value = self._check(value)
                self.bits[value // 8] |= 1 << (value % 8)

        def discard(self, value):
                "يزيل قيمة إن وُجدت."
                value = self._check(value)
                self.bits[value // 8] &= ~(1 << (value % 8)) & 0xFF

        def __contains__(self, value):
                value = self._check(value)
                return bool(self.bits[value // 8] & (1 << (value % 8)))

        def __len__(self):
                return sum(bin(byte).count("1") for byte in self.bits)

        def to_list(self):
                "القيم المرتبة."
                return [value for value in range(self.max_value + 1) if value in self]

        def union(self, other):
                "اتحاد مجموعتين."
                if not isinstance(other, BitmapSet) or other.max_value != self.max_value:
                        raise ValueError("incompatible bitmap")
                out = BitmapSet(self.max_value)
                for index in range(len(self.bits)):
                        out.bits[index] = self.bits[index] | other.bits[index]
                return out

        def intersection(self, other):
                "تقاطع مجموعتين."
                if not isinstance(other, BitmapSet) or other.max_value != self.max_value:
                        raise ValueError("incompatible bitmap")
                out = BitmapSet(self.max_value)
                for index in range(len(self.bits)):
                        out.bits[index] = self.bits[index] & other.bits[index]
                return out

        def clear(self):
                "يفرّغ المجموعة."
                self.bits = bytearray(len(self.bits))


def bit_count(value):
        "عدد البتات المضبوطة في عدد صحيح."
        value = int(value)
        if value < 0:
                raise ValueError("negative")
        return bin(value).count("1")


def next_power_of_two(value):
        "أصغر قوة 2 >= value."
        value = int(value)
        if value < 1:
                return 1
        return 1 << (value - 1).bit_length()


__all__ = ["BitmapSet", "bit_count", "next_power_of_two"]
