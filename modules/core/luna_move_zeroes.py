"""luna_move_zeroes — نقل الأصفار وترتيب القوائم.

ثلاثية خفيفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def move_zeroes(values):
    "يزحزح الأصفار للنهاية مع الحفاظ على الترتيب."
    non_zero = [v for v in values if v != 0]
    return non_zero + [0] * (len(values) - len(non_zero))


def move_to_front(values, target=0):
    "يزحزح العنصر المستهدف إلى البداية."
    rest = [v for v in values if v != target]
    return [target] * (len(values) - len(rest)) + rest


def partition_parity(values):
    "زوجي أولًا ثم فردي مع حفظ ترتيب كل فئة."
    even = [v for v in values if v % 2 == 0]
    odd = [v for v in values if v % 2 != 0]
    return even + odd


def sort_colors(values):
    "0 و1 و2 بثلاثة مؤشرات."
    out = list(values)
    low = 0
    mid = 0
    high = len(out) - 1
    while mid <= high:
        if out[mid] == 0:
            out[low], out[mid] = out[mid], out[low]
            low += 1
            mid += 1
        elif out[mid] == 2:
            out[mid], out[high] = out[high], out[mid]
            high -= 1
        else:
            mid += 1
    return out


def compact_values(values, keep):
    "يبقي القيم المطلوبة فقط."
    keep_set = set(keep)
    return [v for v in values if v in keep_set]


def dedupe_adjacent(values):
    "يحذف المتكرر المتجاور."
    out = []
    for value in values:
        if not out or out[-1] != value:
            out.append(value)
    return out


def swap_positions(values, i, j):
    "يبدل موضعين مع تحقق."
    values = list(values)
    if not (0 <= i < len(values) and 0 <= j < len(values)):
        raise IndexError("bad swap positions")
    values[i], values[j] = values[j], values[i]
    return values


def rotate_pairs(a, b):
    "يبدل عناصر متقابلة بين قائمتين متساويتين."
    if len(a) != len(b):
        raise ValueError("length mismatch")
    return list(b), list(a)


__all__ = [
    "move_zeroes", "move_to_front", "partition_parity", "sort_colors",
    "compact_values", "dedupe_adjacent", "swap_positions", "rotate_pairs",
]
