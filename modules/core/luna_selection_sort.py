"""luna_selection_sort — ترتيب بالاختيار.

تبديل أدنى حد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def selection_sort(values, key=None, reverse=False):
        "ترتيب بالاختيار."
        values = list(values)
        size = len(values)
        def take(v):
                return v if key is None else key(v)
        for index in range(size):
            extreme = index
            for probe in range(index + 1, size):
                a = take(values[probe])
                b = take(values[extreme])
                better = a > b if reverse else a < b
                if better:
                    extreme = probe
            if extreme != index:
                values[index], values[extreme] = values[extreme], values[index]
        return values


def selection_steps(values):
        "عدد التبديلات في الترتيب بالاختيار."
        values = list(values)
        size = len(values)
        swaps = 0
        for index in range(size):
            minimum = index
            for probe in range(index + 1, size):
                if values[probe] < values[minimum]:
                    minimum = probe
            if minimum != index:
                values[index], values[minimum] = values[minimum], values[index]
                swaps += 1
        return values, swaps


def argmin(values):
        "دليل أصغر عنصر."
        values = list(values)
        if not values:
            raise ValueError("empty values")
        best = 0
        for index in range(1, len(values)):
            if values[index] < values[best]:
                best = index
        return best


def argmax(values):
        "دليل أكبر عنصر."
        values = list(values)
        if not values:
            raise ValueError("empty values")
        best = 0
        for index in range(1, len(values)):
            if values[index] > values[best]:
                best = index
        return best


def k_extremes(values, k, largest=False):
        "أطراف k قيمًا بالترتيب."
        k = max(0, int(k))
        ordered = selection_sort(values, reverse=largest)
        return ordered[:k]


__all__ = ["selection_sort", "selection_steps", "argmin", "argmax", "k_extremes"]
