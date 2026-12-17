"""luna_two_sum — مجموع عنصرين.

بحث تجزئة ومؤشران للهدف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def two_sum(values, target):
        "فهرسا العنصرين اللذين مجموعهما الهدف."
        values = [int(v) for v in values]
        seen = {}
        for index, value in enumerate(values):
            needed = target - value
            if needed in seen:
                return [seen[needed], index]
            seen[value] = index
        return None


def two_sum_all_pairs(values, target):
        "كل الأزواج الفريدة قيميًا مجموعها الهدف."
        values = [int(v) for v in values]
        seen = set()
        pairs = set()
        for value in values:
            needed = target - value
            if needed in seen:
                pairs.add((min(value, needed), max(value, needed)))
            seen.add(value)
        return sorted(pairs)


def two_sum_sorted(sorted_values, target):
        "بمؤشرين على قائمة مرتبة."
        values = list(sorted_values)
        left, right = 0, len(values) - 1
        while left < right:
            current = values[left] + values[right]
            if current == target:
                return [left, right]
            if current < target:
                left += 1
            else:
                right -= 1
        return None


def two_sum_count(values, target):
        "عدد أزواج الفهارس المختلفة."
        values = [int(v) for v in values]
        from collections import Counter
        counts = Counter(values)
        total = 0
        for value in counts:
            needed = target - value
            if needed == value:
                total += counts[value] * (counts[value] - 1) // 2
            elif needed in counts and value < needed:
                total += counts[value] * counts[needed]
        return total


def closest_pair_sum(values, target):
        "أقرب مجموع زوج إلى الهدف."
        values = [int(v) for v in values]
        if len(values) < 2:
            raise ValueError("need at least two values")
        values.sort()
        left, right = 0, len(values) - 1
        best = values[0] + values[1]
        while left < right:
            current = values[left] + values[right]
            if abs(current - target) < abs(best - target):
                best = current
            if current == target:
                return current
            if current < target:
                left += 1
            else:
                right -= 1
        return best


__all__ = [
        "two_sum", "two_sum_all_pairs", "two_sum_sorted",
        "two_sum_count", "closest_pair_sum",
]
