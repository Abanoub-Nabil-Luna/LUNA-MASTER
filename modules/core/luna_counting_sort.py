"""luna_counting_sort — ترتيب عدّ صحيح.

لكلاف غير سالبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def counting_sort(values, max_value=None):
        "يرتب أعدادًا غير سالبة بالعدّ."
        values = list(values)
        if not values:
                return []
        if any(v < 0 for v in values):
                raise ValueError("counting sort needs non-negative values")
        limit = max_value if max_value is not None else max(values)
        limit = int(limit)
        if limit < 0:
                raise ValueError("max_value must be non-negative")
        counts = [0] * (limit + 1)
        for value in values:
                if value > limit:
                        raise ValueError("value exceeds max_value")
                counts[value] += 1
        out = []
        for value, count in enumerate(counts):
                out.extend([value] * count)
        return out


def counting_sort_stable(items, key, max_value=None):
        "ترتيب عدّ مستقر لمفاتيح صحيحة."
        items = list(items)
        if not items:
                return []
        keys = [int(key(item)) for item in items]
        if any(k < 0 for k in keys):
                raise ValueError("keys must be non-negative")
        limit = max_value if max_value is not None else max(keys)
        counts = [0] * (int(limit) + 1)
        for k in keys:
                if k > limit:
                        raise ValueError("key exceeds max_value")
                counts[k] += 1
        positions = [0] * (len(counts) + 1)
        for index, count in enumerate(counts):
                positions[index + 1] = positions[index] + count
        out = [None] * len(items)
        for item, k in zip(items, keys):
                out[positions[k]] = item
                positions[k] += 1
        return out


def digit_sort(values):
        "ترتيب بالأرقام المنفردة (مثال عدّ)."
        return counting_sort_stable(values, lambda v: v % 10, max_value=9)


def frequency_table(values, max_value=None):
        "جدول تكرار مباشر."
        values = list(values)
        if not values:
                return {}
        if any(v < 0 for v in values):
                raise ValueError("non-negative required")
        limit = max_value if max_value is not None else max(values)
        table = {v: 0 for v in range(int(limit) + 1)}
        for value in values:
                if value > limit:
                        raise ValueError("value exceeds max_value")
                table[value] += 1
        return table


__all__ = ["counting_sort", "counting_sort_stable", "digit_sort", "frequency_table"]
