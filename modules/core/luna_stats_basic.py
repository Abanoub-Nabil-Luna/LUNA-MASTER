"""luna_stats_basic — إحصاء وصفية أساسية: وسط، وسطي، منوال، تباين، انحراف.

بدون مكتبة statistics أو numpy؛ تنفيذ نقي مع معالجة قوائم فارغة.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def mean(values):
    "الوسط الحسابي."
    if not values:
        raise ValueError("empty data")
    return sum(values) / len(values)


def median(values):
    "الوسطي مع متوسط العددين عند التساوي."
    if not values:
        raise ValueError("empty data")
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2.0


def mode(values):
    "المنوال (الأكثر تكرارًا)؛ عند التعادل يرجع الأصغر رقميًا."
    if not values:
        raise ValueError("empty data")
    counts = {}
    for v in values:
        counts[v] = counts.get(v, 0) + 1
    best = max(counts.values())
    winners = [v for v, c in counts.items() if c == best]
    return min(winners)


def variance(values, sample=False):
    "التباين (محابي للعينة عند sample=True بقسمة n-1)."
    if len(values) < (2 if sample else 1):
        raise ValueError("not enough data")
    mu = mean(values)
    ss = sum((v - mu) ** 2 for v in values)
    denom = len(values) - 1 if sample else len(values)
    return ss / denom


def stdev(values, sample=False):
    "الانحراف المعياري."
    return _math.sqrt(variance(values, sample))


def min_max(values):
    "أصغر وأكبر قيمة كزوج."
    if not values:
        raise ValueError("empty data")
    return min(values), max(values)


def range_of(values):
    "المدى (الأكبر ناقص الأصغر)."
    low, high = min_max(values)
    return high - low


def quantile(values, q):
    "الكمية q في [0,1] بطريقة الاستيفاء الخطي."
    if not 0 <= q <= 1:
        raise ValueError("q must be in [0,1]")
    if not values:
        raise ValueError("empty data")
    ordered = sorted(values)
    n = len(ordered)
    pos = q * (n - 1)
    low = int(_math.floor(pos))
    high = int(_math.ceil(pos))
    frac = pos - low
    return ordered[low] * (1 - frac) + ordered[high] * frac


def iqr(values):
    "المدى الربيعي."
    return quantile(values, 0.75) - quantile(values, 0.25)


def z_scores(values):
    "درجات z لعينة كاملة؛ يرفع عند انحراف صفري."
    mu = mean(values)
    sigma = stdev(values)
    if sigma == 0:
        raise ValueError("zero stdev")
    return [(v - mu) / sigma for v in values]


def outliers_iqr(values, factor=1.5):
    "القيم الشاذة بمعيار IQR."
    q1 = quantile(values, 0.25)
    q3 = quantile(values, 0.75)
    spread = iqr(values)
    low = q1 - factor * spread
    high = q3 + factor * spread
    return [v for v in values if v < low or v > high]


def summarize(values):
    "ملخص شامل في قاموس واحد."
    if not values:
        raise ValueError("empty data")
    mu = mean(values)
    return {
        "n": len(values),
        "mean": mu,
        "median": median(values),
        "mode": mode(values),
        "min": min(values),
        "max": max(values),
        "range": range_of(values),
        "variance": variance(values),
        "stdev": stdev(values),
        "q1": quantile(values, 0.25),
        "q3": quantile(values, 0.75),
        "iqr": iqr(values),
    }


__all__ = [
    "mean", "median", "mode", "variance", "stdev", "min_max", "range_of",
    "quantile", "iqr", "z_scores", "outliers_iqr", "summarize",
]
