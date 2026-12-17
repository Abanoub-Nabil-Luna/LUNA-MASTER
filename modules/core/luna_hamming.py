"""luna_hamming — مسافات وتوافقات هامنغ.

مسافة هامنغ وأرقام هامنغ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hamming_distance(a, b):
    "مسافة هامنغ بين نصين متساويي الطول."
    a = str(a)
    b = str(b)
    if len(a) != len(b):
        raise ValueError("lengths differ")
    return sum(1 for x, y in zip(a, b) if x != y)


def hamming_similarity(a, b):
    "نسبة التطابق 0..1."
    if not str(a) and not str(b):
        return 1.0
    distance = hamming_distance(a, b)
    return 1.0 - distance / len(str(a))


def bit_distance(value_a, value_b):
    "عدد البتات المختلفة بين عددين."
    return bin(int(value_a) ^ int(value_b)).count("1")


def binary_weight(value):
    "وزن هامنغ لعدد (عدد البتات الواحدة)."
    return bin(int(value)).count("1")


def hamming_numbers(count):
    "أرقام هامنغ: 2^a 3^b 5^c."
    count = int(count)
    if count < 0:
        raise ValueError("count must be non-negative")
    out = [1]
    i2 = i3 = i5 = 0
    while len(out) < count:
        candidate = min(out[i2] * 2, out[i3] * 3, out[i5] * 5)
        out.append(candidate)
        if candidate == out[i2] * 2:
            i2 += 1
        if candidate == out[i3] * 3:
            i3 += 1
        if candidate == out[i5] * 5:
            i5 += 1
    return out


def is_hamming_number(value):
    "هل العدد من أرقام هامنغ؟"
    value = int(value)
    if value <= 0:
        return False
    for factor in (2, 3, 5):
        while value % factor == 0:
            value //= factor
    return value == 1


def normalized_distance(a, b):
    "مسافة مقيسة على أطول طول."
    if len(a) != len(b):
        longer = max(len(str(a)), len(str(b)))
        shorter_distance = hamming_distance(a[: min(len(a), len(b))], b[: min(len(a), len(b))])
        extra = longer - min(len(a), len(b))
        return (shorter_distance + extra) / longer
    return hamming_distance(a, b) / len(str(a))


__all__ = [
    "hamming_distance", "hamming_similarity", "bit_distance",
    "binary_weight", "hamming_numbers", "is_hamming_number",
    "normalized_distance",
]
