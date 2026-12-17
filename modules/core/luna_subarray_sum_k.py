"""luna_subarray_sum_k — مجاميع الأجزاء.

عدد الأجزاء بمجموع محدد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def subarray_sum_count(values, target):
        "عدد الأجزاء المتصلة مجموعها الهدف (بادئات + قاموس)."
        values = [int(v) for v in values]
        target = int(target)
        counts = {0: 1}
        running = 0
        total = 0
        for value in values:
                running += value
                total += counts.get(running - target, 0)
                counts[running] = counts.get(running, 0) + 1
        return total


def subarray_sum_bruteforce(values, target):
        "نفس العد بالقوة الغاشمة."
        values = [int(v) for v in values]
        target = int(target)
        count = 0
        for start in range(len(values)):
                running = 0
                for end in range(start, len(values)):
                        running += values[end]
                        if running == target:
                                count += 1
        return count


def longest_subarray_sum_k(values, target):
        "أطول جزء متصل بمجموع الهدف."
        values = [int(v) for v in values]
        target = int(target)
        first_seen = {0: -1}
        running = 0
        best = 0
        for index, value in enumerate(values):
                running += value
                if running - target in first_seen:
                        best = max(best, index - first_seen[running - target])
                if running not in first_seen:
                        first_seen[running] = index
        return best


def subarray_sum_zero(values):
        "أول جزء مجموعه صفر أو None."
        values = [int(v) for v in values]
        first_seen = {0: -1}
        running = 0
        for index, value in enumerate(values):
                running += value
                if running in first_seen:
                        return values[first_seen[running] + 1:index + 1]
                first_seen[running] = index
        return None


__all__ = [
        "subarray_sum_count", "subarray_sum_bruteforce",
        "longest_subarray_sum_k", "subarray_sum_zero",
]
