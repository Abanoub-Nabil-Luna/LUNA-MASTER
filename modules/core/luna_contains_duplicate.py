"""luna_contains_duplicate — كشف التكرار.

فحوص تكرار بثلاث طرق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def contains_duplicate(values):
        "هل يوجد أي تكرار؟"
        values = list(values)
        return len(set(values)) != len(values)


def contains_nearby_duplicate(values, distance):
        "تكرار ضمن مسافة فهرسية."
        values = list(values)
        distance = int(distance)
        if distance < 0:
                raise ValueError("distance must be non-negative")
        last_seen = {}
        for index, value in enumerate(values):
                if value in last_seen and index - last_seen[value] <= distance:
                        return True
                last_seen[value] = index
        return False


def contains_all(values, required):
        "هل تحوي القائمة كل العناصر المطلوبة؟"
        present = set(values)
        return all(item in present for item in required)


def has_any_common(values, other):
        "هل بين القائمتين عنصر مشترك؟"
        return bool(set(values) & set(other))


def count_duplicates(values):
        "عدد القيم المكررة (الأنواع المكررة)."
        values = list(values)
        from collections import Counter
        counts = Counter(values)
        return sum(1 for count in counts.values() if count > 1)


__all__ = [
        "contains_duplicate", "contains_nearby_duplicate", "contains_all",
        "has_any_common", "count_duplicates",
]
