"""luna_bucketize — توزيع عناصر على صناديق (أرقام أو فئات أو نص).

تجميع بالمفاتيح، حدود مخصصة، وتصنيف بأوصاف عربية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def by_bins(values, bounds, labels=None):
    "يوزع القيم على صناديق مرقمة أو معنونة بالحدود."
    if len(bounds) < 2:
        raise ValueError("bounds need at least 2 edges")
    buckets = {}
    for v in values:
        fv = float(v)
        placed = False
        for i in range(len(bounds) - 1):
            last = i == len(bounds) - 2
            if (bounds[i] <= fv < bounds[i + 1]) or (last and bounds[i] <= fv <= bounds[i + 1]):
                key = labels[i] if labels else str(i)
                buckets.setdefault(key, []).append(v)
                placed = True
                break
        if not placed:
            buckets.setdefault("_out", []).append(v)
    return buckets


def age_groups(ages):
    "تصنيف أعمار لمجموعات عربية."
    bounds = [0, 13, 18, 40, 60, 200]
    labels = ["طفل", "مراهق", "شاب", "بالغ", "كبير"]
    return by_bins(ages, bounds, labels)


def by_key(pairs):
    "يجمع (مفتاح، قيمة) إلى قاموس مفاتيح وقوائم قيم."
    out = {}
    for key, value in pairs:
        out.setdefault(key, []).append(value)
    return out


def count_by_key(pairs):
    "يعدّ العناصر لكل مفتاح."
    counts = {}
    for key, _value in pairs:
        counts[key] = counts.get(key, 0) + 1
    return counts


def by_predicate(values, predicates, other_label="_other"):
    "يوزع القيم على حزم حسب دوال شرطية بالترتيب."
    buckets = {}
    for v in values:
        placed = False
        for idx, pred in enumerate(predicates):
            label = pred[0] if isinstance(pred, tuple) else "group" + str(idx)
            func = pred[1] if isinstance(pred, tuple) else pred
            try:
                if func(v):
                    buckets.setdefault(label, []).append(v)
                    placed = True
                    break
            except Exception:
                continue
        if not placed:
            buckets.setdefault(other_label, []).append(v)
    return buckets


def quantile_bins(values, k=4):
    "يوزع القيم على k صناديق بحسب الكميات (quartiles افتراضيًا)."
    if k < 2:
        raise ValueError("k must be >= 2")
    ordered = sorted(float(v) for v in values)
    if not ordered:
        return {}
    bounds = [ordered[0]]
    for i in range(1, k):
        idx = int(len(ordered) * i / k)
        bounds.append(ordered[idx])
    bounds.append(ordered[-1])
    cleaned = [bounds[0]]
    for b in bounds[1:]:
        if b > cleaned[-1]:
            cleaned.append(b)
    if len(cleaned) < 2:
        cleaned = [ordered[0] - 0.5, ordered[-1] + 0.5]
    return by_bins(values, cleaned)


def sizes(buckets):
    "أحجام الحزم مرتبة بالاسم."
    return {key: len(vals) for key, vals in sorted(buckets.items())}


def largest_bucket(buckets):
    "أكبر حزمة بالحجم."
    if not buckets:
        return None, 0
    best = max(buckets, key=lambda k: len(buckets[k]))
    return best, len(buckets[best])


__all__ = [
    "by_bins", "age_groups", "by_key", "count_by_key", "by_predicate",
    "quantile_bins", "sizes", "largest_bucket",
]
