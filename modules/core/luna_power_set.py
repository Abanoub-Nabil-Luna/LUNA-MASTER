"""luna_power_set — المجموعة القوة.

كل المجموعات الجزئية وأنساق التوليد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from itertools import combinations


def power_set(values):
        "كل المجموعات الجزئية كقوائم (الترتيب يتبع الأصفار الثنائية)."
        values = list(values)
        size = len(values)
        out = []
        for mask in range(1 << size):
            subset = [values[i] for i in range(size) if mask & (1 << i)]
            out.append(subset)
        return out


def subsets_of_size(values, k):
        "كل المجموعات الجزئية بطول محدد."
        values = list(values)
        k = int(k)
        if k < 0 or k > len(values):
                return []
        return [list(c) for c in combinations(values, k)]


def permutations_of(values, k=None):
        "تبديلات بطول k أو الكل."
        values = list(values)
        if k is None:
                k = len(values)
        k = int(k)
        if k < 0 or k > len(values):
                return []
        from itertools import permutations
        return [list(p) for p in permutations(values, k)]


def all_subsequences(text):
        "كل المتتاليات الفرعية لنص (الفراغ يُدعى كما هو)."
        text = str(text)
        size = len(text)
        out = set()
        for mask in range(1 << size):
            piece = "".join(text[i] for i in range(size) if mask & (1 << i))
            out.add(piece)
        return sorted(out)


def count_subsets_with_sum(values, target):
        "عدد المجموعات الجزئية مجموعها الهدف (بالتنقيط)."
        values = [int(v) for v in values]
        target = int(target)
        if target < 0:
                return 0
        table = [1] + [0] * target
        for value in values:
                for total in range(target, value - 1, -1):
                        table[total] += table[total - value]
        return table[target]


__all__ = [
        "power_set", "subsets_of_size", "permutations_of",
        "all_subsequences", "count_subsets_with_sum",
]
