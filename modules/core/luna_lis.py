"""luna_lis — أطول تتابع متزايد.

طول واستعادة وتنويعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import bisect


def lis_length(values, strict=True):
        "طول أطول تتابع متزايد."
        values = list(values)
        if not values:
                return 0
        tails = []
        for value in values:
                if strict:
                        position = bisect.bisect_left(tails, value)
                else:
                        position = bisect.bisect_right(tails, value)
                if position == len(tails):
                        tails.append(value)
                else:
                        tails[position] = value
        return len(tails)


def lis_sequence(values):
        "أطول تتابع متزايد نفسه."
        values = list(values)
        if not values:
                return []
        tails = []
        tails_indices = []
        parents = [-1] * len(values)
        for index, value in enumerate(values):
                position = bisect.bisect_left(tails, value)
                if position == len(tails):
                        tails.append(value)
                        tails_indices.append(index)
                else:
                        tails[position] = value
                        tails_indices[position] = index
                parents[index] = tails_indices[position - 1] if position > 0 else -1
        result = []
        cursor = tails_indices[-1]
        while cursor != -1:
                result.append(values[cursor])
                cursor = parents[cursor]
        return result[::-1]


def lds_length(values):
        "أطول تتابع متناقص."
        return lis_length([-v for v in values])


def min_removals_for_sorted(values):
        "أقل حذف للوصول لترتيب متزايد."
        return len(values) - lis_length(values)


def longest_bitonic(values):
        "أطول تتابع ثنائي الاتجاه (صعود ثم هبوط)."
        values = list(values)
        size = len(values)
        if size == 0:
                return 0
        up = [1] * size
        down = [1] * size
        for i in range(size):
                for j in range(i):
                        if values[j] < values[i]:
                                up[i] = max(up[i], up[j] + 1)
        for i in range(size - 1, -1, -1):
                for j in range(size - 1, i, -1):
                        if values[j] < values[i]:
                                down[i] = max(down[i], down[j] + 1)
        return max(up[i] + down[i] - 1 for i in range(size))


__all__ = ["lis_length", "lis_sequence", "lds_length", "min_removals_for_sorted", "longest_bitonic"]
