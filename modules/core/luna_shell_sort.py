"""luna_shell_sort — ترتيب صدفي بفجوات.

فجوات كنوث. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def shell_sort(values, key=None, reverse=False):
        "ترتيب صدفي."
        values = list(values)
        size = len(values)
        def take(v):
                return v if key is None else key(v)
        gap = 1
        while gap < size // 3:
                gap = gap * 3 + 1
        while gap >= 1:
                for index in range(gap, size):
                        current = values[index]
                        position = index
                        while position >= gap and (
                                (take(current) < take(values[position - gap]))
                                != reverse
                                and take(current) != take(values[position - gap])
                                or (take(current) < take(values[position - gap]))
                        ):
                                values[position] = values[position - gap]
                                position -= gap
                        values[position] = current
                gap //= 3
        return values


def shell_sort_simple(values):
        "نسخة مبسطة بفجوات نصفية."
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
        "متتالية فجوات كنوث حتى حد."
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
