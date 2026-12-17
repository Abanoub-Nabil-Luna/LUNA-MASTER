"""luna_find_median — إيجاد الوسيط.

وسيط قوائم غير مرتبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def median(values):
        "وسيط قائمة أرقام."
        values = sorted(float(v) for v in values)
        size = len(values)
        if size == 0:
                raise ValueError("empty values")
        mid = size // 2
        if size % 2:
                return values[mid]
        return (values[mid - 1] + values[mid]) / 2


def median_of_medians(values):
        "وسيط بخوارزمية وسيط الوسطائين (تقريبي بدقة كاملة للتحديد)."
        values = [int(v) for v in values]
        if not values:
                raise ValueError("empty values")
        return _select(values, len(values) // 2)


def _select(values, target):
        "اختيار العنصر ذي الترتيب target."
        if len(values) <= 5:
                return sorted(values)[target]
        chunks = [values[i:i + 5] for i in range(0, len(values), 5)]
        medians = [sorted(chunk)[len(chunk) // 2] for chunk in chunks]
        pivot = _select(medians, len(medians) // 2)
        smaller = [v for v in values if v < pivot]
        equal = [v for v in values if v == pivot]
        larger = [v for v in values if v > pivot]
        if target < len(smaller):
                return _select(smaller, target)
        if target < len(smaller) + len(equal):
                return pivot
        return _select(larger, target - len(smaller) - len(equal))


def median_ignoring_none(values):
        "وسيط متجاهلًا قيم None."
        filtered = [v for v in values if v is not None]
        return median(filtered)


def quartile_median_split(values):
        "الوسيط مع وسيطي النصفين."
        values = sorted(float(v) for v in values)
        if not values:
                raise ValueError("empty values")
        size = len(values)
        mid = size // 2
        lower = values[:mid]
        upper = values[(mid + 1) if size % 2 else mid:]
        return {
                "median": median(values),
                "q1": median(lower) if lower else None,
                "q3": median(upper) if upper else None,
        }


__all__ = [
        "median", "median_of_medians", "median_ignoring_none",
        "quartile_median_split",
]
