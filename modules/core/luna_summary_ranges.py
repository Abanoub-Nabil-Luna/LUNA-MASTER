"""luna_summary_ranges — تلخيص المجالات.

مجاميع متتالية كسلاسل مجالات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def summarize(values):
        "مجالات متتالية كسلاسل مثل 0->2."
        values = sorted(int(v) for v in values)
        out = []
        index = 0
        size = len(values)
        while index < size:
                start = values[index]
                end = start
                while index + 1 < size and values[index + 1] == end + 1:
                        end += 1
                        index += 1
                if start == end:
                        out.append(str(start))
                else:
                        out.append(str(start) + "->" + str(end))
                index += 1
        return out


def summarize_pairs(values):
        "مجالات كأزواج (بداية، نهاية)."
        values = sorted(int(v) for v in values)
        out = []
        index = 0
        size = len(values)
        while index < size:
                start = end = values[index]
                while index + 1 < size and values[index + 1] == end + 1:
                        end += 1
                        index += 1
                out.append((start, end))
                index += 1
        return out


def missing_ranges(values, low, high):
        "المجالات الغائبة داخل حدود."
        values = sorted(int(v) for v in values)
        low = int(low)
        high = int(high)
        if low > high:
                return []
        out = []
        current = low
        for value in values:
                if value > current:
                        if value - 1 >= current:
                                if value - 1 > current:
                                        out.append(str(current) + "->" + str(value - 1))
                                else:
                                        out.append(str(current))
                if value >= current:
                        current = value + 1
        if current <= high:
                if current < high:
                        out.append(str(current) + "->" + str(high))
                else:
                        out.append(str(current))
        return out


def longest_run(values):
        "طول أطول متتالية أعداد متصلة."
        values = set(int(v) for v in values)
        best = 0
        for value in values:
                if value - 1 not in values:
                        current = value
                        length = 1
                        while current + 1 in values:
                                current += 1
                                length += 1
                        best = max(best, length)
        return best


__all__ = [
        "summarize", "summarize_pairs", "missing_ranges", "longest_run",
]
