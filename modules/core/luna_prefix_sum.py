"""luna_prefix_sum — مجاميع البادئات والفروق.

مصفوفة بادئة وفهرس فرق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def prefix_sums(values):
    "مجاميع بادئة شاملة."
    out = []
    total = 0
    for value in values:
        total += value
        out.append(total)
    return out


def exclusive_prefix(values, initial=0):
    "مجاميع بادئة حصرية مع قيمة ابتدائية."
    out = []
    total = initial
    for value in values:
        out.append(total)
        total += value
    return out


def range_sum(values, start, end):
    "مجموع الشريحة الشاملة."
    if start < 0 or end >= len(values) or start > end:
        raise IndexError("bad range")
    prefix = prefix_sums(values)
    return prefix[end] - (prefix[start - 1] if start > 0 else 0)


def build_query_table(values):
    "يبني جدول استعلام."
    return prefix_sums(values)


def query_table(table, start, end):
    "يستعلم من الجدول."
    if start < 0 or end >= len(table) or start > end:
        raise IndexError("bad range")
    return table[end] - (table[start - 1] if start > 0 else 0)


def difference_array(length, updates):
    "يحول تحديثات مدى إلى مصفوفة فرق."
    diff = [0] * length
    for start, end, delta in updates:
        if not (0 <= start <= end < length):
            raise IndexError("bad update range")
        diff[start] += delta
        if end + 1 < length:
            diff[end + 1] -= delta
    return diff


def apply_difference(diff):
    "يطبق مصفوفة الفرق."
    return prefix_sums(diff)


def range_update(values, start, end, delta):
    "تحديث مدى كامل دفعة واحدة."
    length = len(values)
    diff = difference_array(length, [(start, end, delta)])
    applied = apply_difference(diff)
    return [value + applied[i] for i, value in enumerate(values)]


def count_smaller_than(values, threshold):
    "عدد العناصر أصغر من حد (عبر ترتيب)."
    ordered = sorted(values)
    count = 0
    for value in ordered:
        if value < threshold:
            count += 1
        else:
            break
    return count


def pivot_balance(values):
    "فهرس التوازن أو -1."
    total = sum(values)
    left = 0
    for index, value in enumerate(values):
        if left == total - left - value:
            return index
        left += value
    return -1


__all__ = [
    "prefix_sums", "exclusive_prefix", "range_sum", "build_query_table",
    "query_table", "difference_array", "apply_difference",
    "range_update", "count_smaller_than", "pivot_balance",
]
