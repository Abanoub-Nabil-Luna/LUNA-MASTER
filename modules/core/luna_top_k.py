"""luna_top_k — اختيار الأعلى والأدنى.

بدون ترتيب كامل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def top_k(values, k, key=None):
        "أكبر k عنصرًا تنازليًا."
        k = max(0, int(k))
        if k == 0 or not values:
                return []
        if key is not None:
                return sorted(values, key=key, reverse=True)[:k]
        return sorted(values, reverse=True)[:k]


def bottom_k(values, k, key=None):
        "أصغر k عنصرًا تصاعديًا."
        k = max(0, int(k))
        if k == 0 or not values:
                return []
        if key is not None:
                return sorted(values, key=key)[:k]
        return sorted(values)[:k]


def top_k_indices(values, k):
        "أدلة أكبر k عنصرًا."
        k = max(0, int(k))
        order = sorted(range(len(values)), key=lambda i: (-values[i], i))
        return order[:k]


def nlargest_pairs(pairs, k):
        "أزواج (اسم، قيمة) الأعلى."
        return sorted(pairs, key=lambda p: (-p[1], p[0]))[: max(0, int(k))]


def percentile(values, pct):
        "قيمة مئين 0..100 بالاستيفاء الخطي."
        values = sorted(values)
        if not values:
                raise ValueError("empty values")
        pct = min(100.0, max(0.0, float(pct)))
        if len(values) == 1:
                return values[0]
        rank = (len(values) - 1) * pct / 100.0
        low = int(rank)
        high = min(low + 1, len(values) - 1)
        fraction = rank - low
        return values[low] * (1 - fraction) + values[high] * fraction


def median_of(values):
        "وسيط عبر المئين 50."
        return percentile(values, 50)


def cutoff_threshold(values, keep):
        "حد يُبقي أعلى keep عنصرًا."
        values = list(values)
        keep = max(1, min(int(keep), len(values)))
        ordered = sorted(values, reverse=True)
        return ordered[keep - 1]


def top_k_stable(values, k):
        "أكبر k مع الحفاظ على ترتيب الظهور."
        k = max(0, int(k))
        order = sorted(range(len(values)), key=lambda i: (-values[i], i))[:k]
        selected = set(order)
        return [v for i, v in enumerate(values) if i in selected]


__all__ = [
        "top_k", "bottom_k", "top_k_indices", "nlargest_pairs",
        "percentile", "median_of", "cutoff_threshold", "top_k_stable",
]
