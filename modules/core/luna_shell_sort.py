"""luna_shell_sort — ترتيب صدفي بفجوات.

فجوات كنوث. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def shell_sort(values, key=None, reverse=False):
        "ترتيب صدفي بفجوات كنوث."
        values = list(values)
        size = len(values)

        def take(v):
                return v if key is None else key(v)

        def comes_before(a, b):
                if reverse:
                        return take(a) > take(b)
                return take(a) < take(b)

        gap = 1
        while gap < size // 3:
                gap = gap * 3 + 1
        while gap >= 1:
                for index in range(gap, size):
                        current = values[index]
                        position = index
                        while position >= gap and comes_before(current, values[position - gap]):
                                values[position] = values[position - gap]
                                position -= gap
                        values[position] = current
                gap //= 3
        return values


def shell_sort_simple(values):
        "نسخة مبسطة بفجوات نصفية (تصاعدي فقط)."
        values = list(values)
        size = len(values)
        gap = size // 2
        while gap > 0:
                for index in range(gap, size):
                        temp = values[index]
                        position = index
                        while position >= gap and values[position - gap] > temp:
                                values[position] = values[position - gap]
                                position -= gap
                        values[position] = temp
                gap //= 2
        return values


def gap_sequence_knuth(limit):
        "متتالية فجوات كنوث حتى حد (تنازليًا)."
        limit = int(limit)
        gaps = []
        gap = 1
        while gap < limit:
                gaps.append(gap)
                gap = gap * 3 + 1
        return gaps[::-1]


def gap_sequence_shell(limit):
        "متتالية نصفية كلاسيكية."
        limit = int(limit)
        gaps = []
        gap = limit // 2
        while gap > 0:
                gaps.append(gap)
                gap //= 2
        return gaps


__all__ = ["shell_sort", "shell_sort_simple", "gap_sequence_knuth", "gap_sequence_shell"]
