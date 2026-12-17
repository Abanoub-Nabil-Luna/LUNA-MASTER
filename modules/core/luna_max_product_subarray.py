"""luna_max_product_subarray — أكبر حاصل جزء.

ضرب متصل بأقصى وأدنى معًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def max_product_subarray(values):
        "أكبر حاصل ضرب لجزء متصل."
        values = [int(v) for v in values]
        if not values:
                return 0
        best = maximum = minimum = values[0]
        for value in values[1:]:
                candidates = (value, maximum * value, minimum * value)
                maximum = max(candidates)
                minimum = min(candidates)
                best = max(best, maximum)
        return best


def max_product_pair(values):
        "أكبر حاصل لزوج عنصرين."
        values = [int(v) for v in values]
        if len(values) < 2:
                raise ValueError("need two values")
        best = None
        for i in range(len(values)):
                for j in range(i + 1, len(values)):
                        product = values[i] * values[j]
                        if best is None or product > best:
                                best = product
        return best


def min_product_subarray(values):
        "أصغر حاصل ضرب لجزء متصل."
        values = [int(v) for v in values]
        if not values:
                return 0
        worst = maximum = minimum = values[0]
        for value in values[1:]:
                candidates = (value, maximum * value, minimum * value)
                maximum = max(candidates)
                minimum = min(candidates)
                worst = min(worst, minimum)
        return worst


def product_of_all(values):
        "حاصل ضرب كل العناصر."
        result = 1
        for value in values:
                result *= int(value)
        return result


def max_ones_product(values):
        "أكبر حاصل لجزء من أصفار وآحاد (كلها آحاد)."
        values = [int(v) for v in values]
        best = 0
        current = 0
        for value in values:
                if value == 1:
                        current += 1
                        best = max(best, current)
                else:
                        current = 0
        return best


__all__ = [
        "max_product_subarray", "max_product_pair", "min_product_subarray",
        "product_of_all", "max_ones_product",
]
