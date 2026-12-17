"""luna_percentile — مراتب مئوية بطرق متعددة وترتيب بيانات.

الطرق: linear (الافتراضي), nearest, lower, higher, midpoint.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math as _math


def _sorted_copy(values):
    if not values:
        raise ValueError("empty data")
    return sorted(values)


def percentile(values, p, method="linear"):
    "المرتبة p في [0,100] بالطريقة المحددة."
    if not 0 <= p <= 100:
        raise ValueError("p must be in [0,100]")
    ordered = _sorted_copy(values)
    n = len(ordered)
    if n == 1:
        return ordered[0]
    if method == "linear":
        pos = (p / 100.0) * (n - 1)
        low = int(_math.floor(pos))
        high = int(_math.ceil(pos))
        frac = pos - low
        return ordered[low] + (ordered[high] - ordered[low]) * frac
    if method == "nearest":
        pos = round((p / 100.0) * (n - 1))
        return ordered[int(pos)]
    if method == "lower":
        pos = int(_math.floor((p / 100.0) * (n - 1)))
        return ordered[pos]
    if method == "higher":
        pos = int(_math.ceil((p / 100.0) * (n - 1)))
        return ordered[pos]
    if method == "midpoint":
        low = int(_math.floor((p / 100.0) * (n - 1)))
        high = int(_math.ceil((p / 100.0) * (n - 1)))
        return (ordered[low] + ordered[high]) / 2.0
    raise ValueError("unknown method: " + method)


def rank_of(values, value, method="mean"):
    "مرتبة قيمة داخل البيانات (0..100) بأساليب min/mean/max."
    ordered = _sorted_copy(values)
    n = len(ordered)
    if value not in ordered:
        raise ValueError("value not in data")
    first = ordered.index(value)
    last = n - 1 - ordered[::-1].index(value)
    if method == "min":
        return (first + 1) * 100.0 / n
    if method == "max":
        return (last + 1) * 100.0 / n
    if method == "mean":
        return ((first + 1) + (last + 1)) / 2.0 * 100.0 / n
    raise ValueError("unknown method: " + method)


def quartiles(values, method="linear"):
    "الأرباع الثلاثة."
    return (percentile(values, 25, method), percentile(values, 50, method), percentile(values, 75, method))


def deciles(values, method="linear"):
    "العشرات من 10% إلى 90%."
    return [percentile(values, d * 10, method) for d in range(1, 10)]


def box_stats(values):
    "ملخص صندوق: min, q1, median, q3, max."
    q1, med, q3 = quartiles(values)
    return {"min": min(values), "q1": q1, "median": med, "q3": q3, "max": max(values)}


def winsorize(values, lower_pct=5, upper_pct=95):
    "يقتص القيم عند مئينين محددين."
    low = percentile(values, lower_pct)
    high = percentile(values, upper_pct)
    return [min(max(v, low), high) for v in values]


def trimmed_mean(values, trim_pct=10):
    "وسط مقصوص بنسبة من كل طرف."
    if trim_pct < 0 or trim_pct >= 50:
        raise ValueError("trim_pct must be in [0,50)")
    ordered = _sorted_copy(values)
    k = int(len(ordered) * trim_pct / 100.0)
    if k * 2 >= len(ordered):
        raise ValueError("trim too large for data size")
    kept = ordered[k:len(ordered) - k]
    return sum(kept) / len(kept)


def cumulative_distribution(values):
    "الدالة التراكمية: قائمة (قيمة، مئين تراكمي) للبيانات المرتبة الفريدة."
    ordered = _sorted_copy(values)
    n = len(ordered)
    out = []
    seen = set()
    for idx, v in enumerate(ordered):
        if v in seen:
            continue
        seen.add(v)
        count = sum(1 for x in ordered if x <= v)
        out.append((v, count * 100.0 / n))
    return out


__all__ = [
    "percentile", "rank_of", "quartiles", "deciles", "box_stats",
    "winsorize", "trimmed_mean", "cumulative_distribution",
]
