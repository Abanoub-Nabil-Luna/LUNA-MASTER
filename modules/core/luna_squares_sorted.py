"""luna_squares_sorted — مربعات مصفوفة مرتبة.

مربعات مصفوفة مرتبة بخط واحد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def sorted_squares(values):
        "مربعات مصفوفة مرتبة (قد تحتوي سالب) في O(n)."
        n = len(values)
        out = [0] * n
        left, right = 0, n - 1
        pos = n - 1
        while left <= right:
                left_sq = values[left] * values[left]
                right_sq = values[right] * values[right]
                if left_sq > right_sq:
                        out[pos] = left_sq
                        left += 1
                else:
                        out[pos] = right_sq
                        right -= 1
                pos -= 1
        return out


def sorted_abs_merge(values):
        "يرتب القيم حسب القيمة المطلقة ثم يربّعها."
        ordered = sorted(values, key=abs)
        return [value * value for value in ordered]


def squares_in_range(values, low, high):
        "المربعات الواقعة في مدى [low, high]."
        squares = sorted_squares(values)
        low = int(low)
        high = int(high)
        return [sq for sq in squares if low <= sq <= high]


def count_negative_squares(values):
        "عدد المربعات الناتجة عن قيم سالبة."
        return sum(1 for value in values if value < 0)


def largest_square(values):
        "أكبر مربع في المصفوفة."
        if not values:
                return None
        squares = sorted_squares(values)
        return squares[-1]


def smallest_square(values):
        "أصغر مربع في المصفوفة."
        if not values:
                return None
        squares = sorted_squares(values)
        return squares[0]


__all__ = [
        "sorted_squares", "sorted_abs_merge", "squares_in_range",
        "count_negative_squares", "largest_square", "smallest_square",
]
