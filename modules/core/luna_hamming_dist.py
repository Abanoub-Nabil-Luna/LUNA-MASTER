"""luna_hamming_dist — مسافة هامينغ.

اختلاف المواضع للسلاسل والبتات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hamming_distance(left, right):
        "عدد المواضع المختلفة بين سلسلتين متساويتي الطول."
        left = str(left)
        right = str(right)
        if len(left) != len(right):
                raise ValueError("length mismatch")
        return sum(1 for a, b in zip(left, right) if a != b)


def hamming_ratio(left, right):
        "نسبة التشابه 0..1."
        left = str(left)
        right = str(right)
        if not left and not right:
                return 1.0
        if len(left) != len(right):
                raise ValueError("length mismatch")
        same = sum(1 for a, b in zip(left, right) if a == b)
        return round(same / len(left), 4)


def hamming_bits(left, right):
        "مسافة هامينغ بين عددين بالبتات."
        left = int(left)
        right = int(right)
        if left < 0 or right < 0:
                raise ValueError("non-negative only")
        return bin(left ^ right).count("1")


def hamming_ball(bits, distance):
        "حجم كرة هامينغ حول نقطة (عدد الكلمات ضمن مسافة)."
        bits = int(bits)
        distance = int(distance)
        if bits < 0 or distance < 0:
                raise ValueError("bad input")
        from math import comb
        return sum(comb(bits, k) for k in range(distance + 1))


def min_hamming_pair(values):
        "أصغر مسافة بين أي زوج من السلاسل."
        values = [str(v) for v in values]
        if len(values) < 2:
                raise ValueError("need at least two strings")
        if len(set(len(v) for v in values)) != 1:
                raise ValueError("lengths must match")
        best = None
        for i in range(len(values)):
                for j in range(i + 1, len(values)):
                        distance = hamming_distance(values[i], values[j])
                        if best is None or distance < best:
                                best = distance
        return best


__all__ = [
        "hamming_distance", "hamming_ratio", "hamming_bits",
        "hamming_ball", "min_hamming_pair",
]
