"""luna_mode_of — المنوال والتكرارات.

أكثر القيم شيوعًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def mode_of(values):
        "المنوال (الأصغر عند التعادل)."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        counts = {}
        for value in values:
                counts[value] = counts.get(value, 0) + 1
        best = max(counts.values())
        winners = sorted(v for v, c in counts.items() if c == best)
        return winners[0]


def modes_all(values):
        "كل القيم ذات التكرار الأقصى."
        values = list(values)
        if not values:
                raise ValueError("empty values")
        counts = {}
        for value in values:
                counts[value] = counts.get(value, 0) + 1
        best = max(counts.values())
        return sorted(v for v, c in counts.items() if c == best)


def value_counts(values):
        "جدول تكرار منزل بأعلى تكرار."
        counts = {}
        for value in values:
                counts[value] = counts.get(value, 0) + 1
        return sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))


def frequency_of(values, target):
        "تكرار قيمة محددة."
        return sum(1 for v in values if v == target)


def is_unimodal(values):
        "هل للمنوال تكرار وحيد متفوق؟"
        values = list(values)
        if not values:
                raise ValueError("empty values")
        counts = {}
        for value in values:
                counts[value] = counts.get(value, 0) + 1
        sorted_counts = sorted(counts.values(), reverse=True)
        return len(sorted_counts) == 1 or sorted_counts[0] > sorted_counts[1]


def top_frequent(values, count):
        "أعلى قيم تكرارًا."
        return [value for value, _ in value_counts(values)[: max(0, int(count))]]


__all__ = ["mode_of", "modes_all", "value_counts", "frequency_of", "is_unimodal", "top_frequent"]
