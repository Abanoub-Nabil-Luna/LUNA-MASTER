"""luna_percent_calc — حسابات النسب والفروق والتغيرات المئوية بدقة.

زيادة/نقص، فرق نسبي، توزيع نسبي، وقيم من نسب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def pct_of(part, whole):
    "نسبة جزء من كل (0..100)؛ يرفع عند كل صفري."
    if whole == 0:
        raise ValueError("whole must not be zero")
    return (part / whole) * 100.0


def value_of_pct(pct, whole):
    "القيمة المقابلة لنسبة من كل."
    return (pct / 100.0) * whole


def change(new, old):
    "نسبة التغير من قديم إلى جديد؛ يرفع عند قديم صفري."
    if old == 0:
        raise ValueError("old must not be zero")
    return ((new - old) / abs(old)) * 100.0


def increase(value, pct):
    "يزيد قيمة بنسبة."
    return value * (1 + pct / 100.0)


def decrease(value, pct):
    "ينقص قيمة بنسبة."
    return value * (1 - pct / 100.0)


def relative_difference(a, b):
    "الفرق النسبي المتماثل نسبةً للمتوسط (يدعم المقارنات المتبادلة)."
    mean = (abs(a) + abs(b)) / 2.0
    if mean == 0:
        return 0.0
    return (abs(a - b) / mean) * 100.0


def percentage_point_difference(a, b):
    "فرق النقاط المئوية (لنسبتين كنسب 0..100)."
    return a - b


def distribute(total, weights):
    "يوزع مجموعًا على أوزان بدقة مع تسوية الباقي على آخر عنصر."
    weights = [float(w) for w in weights]
    if not weights or any(w < 0 for w in weights):
        raise ValueError("weights must be non-empty and non-negative")
    total_w = sum(weights)
    if total_w == 0:
        raise ValueError("sum of weights must not be zero")
    raw = [total * w / total_w for w in weights]
    out = [int(x) for x in raw]
    remainder = int(round(total)) - sum(out)
    if remainder:
        out[-1] += remainder
    return out


def weighted_average(values, weights):
    "متوسط مرجح."
    if len(values) != len(weights):
        raise ValueError("values and weights must have equal length")
    total_w = sum(weights)
    if total_w == 0:
        raise ValueError("sum of weights must not be zero")
    return sum(v * w for v, w in zip(values, weights)) / total_w


def markup_and_margin(cost, price):
    "يرجع (هامش ربح على التكلفة %، هامش على البيع %)."
    if cost == 0:
        raise ValueError("cost must not be zero")
    if price == 0:
        raise ValueError("price must not be zero")
    markup = ((price - cost) / cost) * 100.0
    margin = ((price - cost) / price) * 100.0
    return markup, margin


def compound(initial, rate_pct, periods):
    "قيمة مركبة سنوية (أو أي دور) بنسبة ثابتة."
    if periods < 0:
        raise ValueError("periods must be >= 0")
    return initial * ((1 + rate_pct / 100.0) ** periods)


def is_within_tolerance(actual, expected, tolerance_pct):
    "هل القيمة ضمن سماحية نسبية من المتوقع؟"
    if expected == 0:
        return actual == expected
    return abs(actual - expected) / abs(expected) * 100.0 <= tolerance_pct


__all__ = [
    "pct_of", "value_of_pct", "change", "increase", "decrease",
    "relative_difference", "percentage_point_difference", "distribute",
    "weighted_average", "markup_and_margin", "compound", "is_within_tolerance",
]
