"""luna_min_max_scale — تحجيم وتطبيع البيانات.

0..1 ووحدات وإعادة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def min_max_scale(values, new_min=0.0, new_max=1.0):
        "يحجّم إلى مدى جديد."
        values = [float(v) for v in values]
        if not values:
                return []
        if new_min >= new_max:
                raise ValueError("new_min must be below new_max")
        low = min(values)
        high = max(values)
        if high == low:
                return [new_min for _ in values]
        span = high - low
        target = new_max - new_min
        return [round(new_min + (v - low) / span * target, 8) for v in values]


def standardize(values):
        "يوحّد بمتوسط صفر وانحراف 1."
        values = [float(v) for v in values]
        if not values:
                return []
        mean = sum(values) / len(values)
        variance = sum((v - mean) ** 2 for v in values) / len(values)
        deviation = variance ** 0.5
        if deviation == 0:
                return [0.0 for _ in values]
        return [round((v - mean) / deviation, 8) for v in values]


def unit_scale(values):
        "يقسم على أطول قدر (موجب)."
        values = [float(v) for v in values]
        peak = max((abs(v) for v in values), default=0.0)
        if peak == 0:
                return [0.0 for _ in values]
        return [round(v / peak, 8) for v in values]


def total_scale(values):
        "يقسم على المجموع (نسب)."
        values = [float(v) for v in values]
        total = sum(values)
        if total == 0:
                raise ValueError("zero total")
        return [round(v / total, 8) for v in values]


def rescale(value, old_range, new_range):
        "يعيد تحجيم قيمة واحدة بين مديين."
        old_low, old_high = old_range
        new_low, new_high = new_range
        if old_high == old_low:
                raise ValueError("degenerate old range")
        if new_high <= new_low:
                raise ValueError("bad new range")
        fraction = (float(value) - old_low) / (old_high - old_low)
        return new_low + fraction * (new_high - new_low)


def clamp_to_range(values, low, high):
        "يقيد القيم في مدى."
        if low >= high:
                raise ValueError("low must be below high")
        return [min(high, max(low, float(v))) for v in values]


__all__ = [
        "min_max_scale", "standardize", "unit_scale", "total_scale",
        "rescale", "clamp_to_range",
]
