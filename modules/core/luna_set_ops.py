"""luna_set_ops — عمليات مجموعات متقدمة بقوائم وعداد تكرار.

تشابه جاكار، فروق متعددة، وغيرها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def jaccard(a, b):
    "معامل جاكار بين مجموعتين."
    sa, sb = set(a), set(b)
    union = sa | sb
    if not union:
        return 1.0
    return round(len(sa & sb) / len(union), 4)


def overlap_coefficient(a, b):
    "معامل التداخل."
    sa, sb = set(a), set(b)
    smaller = min(len(sa), len(sb))
    if smaller == 0:
        return 0.0
    return round(len(sa & sb) / smaller, 4)


def dice_coefficient(a, b):
    "معامل دايس."
    sa, sb = set(a), set(b)
    total = len(sa) + len(sb)
    if total == 0:
        return 1.0
    return round(2 * len(sa & sb) / total, 4)


def set_difference_all(sets):
    "العناصر الموجودة في مجموعة واحدة فقط (الفرق التماثلي العام)."
    from collections import Counter
    counter = Counter()
    distinct_sets = len(sets)
    for s in sets:
        counter.update(set(s))
    return sorted(k for k, v in counter.items() if v == 1)


def multi_union(sets):
    "اتحاد قائمة مجموعات."
    out = set()
    for s in sets:
        out |= set(s)
    return out


def multi_intersection(sets):
    "تقاطع قائمة مجموعات."
    if not sets:
        return set()
    out = set(sets[0])
    for s in sets[1:]:
        out &= set(s)
    return out


def powerset(items, max_size=None):
    "كل المجموعات الجزئية."
    items = list(items)
    n = len(items)
    max_size = n if max_size is None else min(int(max_size), n)
    if n > 20:
        raise ValueError("powerset too large (max 20 items)")
    out = []
    for mask in range(1 << n):
        subset = [items[i] for i in range(n) if mask & (1 << i)]
        if len(subset) <= max_size:
            out.append(subset)
    return out


def is_subset(a, b, proper=False):
    "هل a مجموعة جزئية من b؟"
    sa, sb = set(a), set(b)
    if proper:
        return sa < sb
    return sa <= sb


def disjoint(a, b):
    "هل مجموعتان منفصلتان؟"
    return not (set(a) & set(b))


def multiset_add(bag, item, count=1):
    "يضيف تكرارًا لقاموس عد."
    bag = dict(bag)
    bag[item] = bag.get(item, 0) + int(count)
    if bag[item] <= 0:
        del bag[item]
    return bag


def multiset_difference(a, b):
    "فرق حقائب (عدادات)."
    out = dict(a)
    for key, count in b.items():
        if key in out:
            out[key] = out[key] - count
            if out[key] <= 0:
                del out[key]
    return out


def multiset_intersection(a, b):
    "تقاطع حقائب بأدنى عد."
    out = {}
    for key, count in a.items():
        if key in b:
            out[key] = min(count, b[key])
    return out


def multiset_union(a, b):
    "اتحاد حقائب بأقصى عد."
    out = dict(a)
    for key, count in b.items():
        out[key] = max(out.get(key, 0), count)
    return out


def multiset_equal(a, b):
    "مطابقة حقائب."
    return {k: v for k, v in a.items() if v > 0} == {k: v for k, v in b.items() if v > 0}


def set_similarity_matrix(sets, metric="jaccard"):
    "مصفوفة تشابه بين مجموعات."
    if metric not in ("jaccard", "dice", "overlap"):
        raise ValueError("unknown metric: " + metric)
    funcs = {"jaccard": jaccard, "dice": dice_coefficient, "overlap": overlap_coefficient}
    func = funcs[metric]
    n = len(sets)
    matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i, n):
            value = func(sets[i], sets[j]) if i != j else 1.0
            matrix[i][j] = value
            matrix[j][i] = value
    return matrix


__all__ = [
    "jaccard", "overlap_coefficient", "dice_coefficient",
    "set_difference_all", "multi_union", "multi_intersection",
    "powerset", "is_subset", "disjoint", "multiset_add",
    "multiset_difference", "multiset_intersection", "multiset_union",
    "multiset_equal", "set_similarity_matrix",
]
