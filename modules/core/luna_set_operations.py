"""luna_set_operations — عمليات مجموعات موسعة.

اتحاد وتشابه وفرق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def union_all(sets):
        "اتحاد قائمة مجموعات."
        out = set()
        for item in sets:
                out |= set(item)
        return out


def intersection_all(sets):
        "تقاطع قائمة مجموعات."
        if not sets:
                return set()
        out = set(sets[0])
        for item in sets[1:]:
                out &= set(item)
        return out


def symmetric_difference(a, b):
        "الفرق المتماثل."
        return set(a) ^ set(b)


def difference_report(a, b):
        "تقرير الفروق بين مجموعتين."
        set_a = set(a)
        set_b = set(b)
        return {
                "only_a": sorted(set_a - set_b),
                "only_b": sorted(set_b - set_a),
                "common": sorted(set_a & set_b),
        }


def jaccard_like(a, b):
        "نسبة تقارب مجموعات 0..1."
        set_a = set(a)
        set_b = set(b)
        union = set_a | set_b
        if not union:
                return 1.0
        return len(set_a & set_b) / len(union)


def power_set(items, max_size=None):
        "كل المجموعات الجزئية."
        items = list(items)
        subsets = [[]]
        for item in items:
                subsets += [subset + [item] for subset in subsets]
        if max_size is not None:
                subsets = [s for s in subsets if len(s) <= int(max_size)]
        return subsets


def is_disjoint_family(sets):
        "هل العائلة متباينة زوجيًا؟"
        seen = set()
        for item in sets:
                elements = set(item)
                if seen & elements:
                        return False
                seen |= elements
        return True


__all__ = [
        "union_all", "intersection_all", "symmetric_difference",
        "difference_report", "jaccard_like", "power_set",
        "is_disjoint_family",
]
