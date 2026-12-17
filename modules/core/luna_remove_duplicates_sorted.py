"""luna_remove_duplicates_sorted — إزالة مكرر مرتب.

حذف التكرار من قائمة مرتبة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def remove_duplicates(values):
        "يزيل التكرار من قائمة مرتبة."
        out = []
        for value in values:
                if not out or out[-1] != value:
                        out.append(value)
        return out


def remove_duplicates_twice(values):
        "يسمح بمرتين لكل قيمة على الأكثر."
        out = []
        for value in values:
                if len(out) < 2 or out[-1] != value or out[-2] != value:
                        out.append(value)
        return out


def dedupe_count(values):
        "عدد القيم الفريدة."
        seen = None
        count = 0
        for value in values:
                if seen is None or value != seen:
                        count += 1
                        seen = value
        return count


def dedupe_with_counts(values):
        "زوج (القيمة، عدد تكرارها المتجاور)."
        out = []
        for value in values:
                if out and out[-1][0] == value:
                        out[-1][1] += 1
                else:
                        out.append([value, 1])
        return [(value, count) for value, count in out]


def is_dedup_sorted(values):
        "هل القائمة مرتبة وبلا تكرار متجاور؟"
        values = list(values)
        return all(values[i] < values[i + 1] for i in range(len(values) - 1))


__all__ = [
        "remove_duplicates", "remove_duplicates_twice", "dedupe_count",
        "dedupe_with_counts", "is_dedup_sorted",
]
