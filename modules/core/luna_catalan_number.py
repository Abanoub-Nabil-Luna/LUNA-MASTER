"""luna_catalan_number — أعداد كاتالان.

أعداد كاتالان وأسئلتها الشهيرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from math import comb


def catalan(n):
        "عدد كاتالان رقم n."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        return comb(2 * n, n) // (n + 1)


def catalan_sequence(count):
        "أول count أعداد كاتالان."
        count = int(count)
        if count < 0:
                raise ValueError("count must be non-negative")
        return [catalan(index) for index in range(count)]


def count_valid_parentheses(pairs):
        "عدد أشكال الأقواس الصحيحة بعدد أزواج."
        return catalan(int(pairs))


def count_binary_trees(nodes):
        "عدد أشجار البحث الثنائية الممكنة."
        return catalan(int(nodes))


def count_paths_diagonal(n):
        "مسارات مونتج كارلو تحت القطر في شبكة n×n."
        return catalan(int(n))


def catalan_mod(n, mod):
        "عدد كاتالان mod قيمة."
        n = int(n)
        mod = int(mod)
        if n < 0 or mod <= 0:
                raise ValueError("bad input")
        return catalan(n) % mod


__all__ = [
        "catalan", "catalan_sequence", "count_valid_parentheses",
        "count_binary_trees", "count_paths_diagonal", "catalan_mod",
]
