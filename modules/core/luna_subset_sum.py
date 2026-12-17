"""luna_subset_sum — مجموع المجموعة الجزئية.

قرار وعدّ وتقسيم متوازن. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def subset_sum_exists(values, target):
        "هل توجد مجموعة جزئية مجموعها الهدف؟"
        values = [int(v) for v in values]
        target = int(target)
        bits = 1
        for value in values:
                bits |= bits << value
        mask = (1 << (target + 1)) - 1
        return (bits & mask) >> target == 1


def subset_sum_pairs(values, target):
        "كل المجموعات الجزئية (قوائم) التي مجموعها الهدف."
        values = [int(v) for v in values]
        target = int(target)
        found = []

        def walk(index, remaining, picked):
                if remaining == 0:
                        found.append(list(picked))
                        return
                if index >= len(values) or remaining < 0:
                        return
                picked.append(values[index])
                walk(index + 1, remaining - values[index], picked)
                picked.pop()
                walk(index + 1, remaining, picked)

        walk(0, target, [])
        return found


def subset_sum_count(values, target):
        "عدد المجموعات الجزئية (الأصفار تُحسب مرة)."
        values = [int(v) for v in values]
        target = int(target)
        if target < 0:
                return 0
        table = [1] + [0] * target
        for value in values:
                for total in range(target, value - 1, -1):
                        table[total] += table[total - value]
        return table[target]


def can_partition_equal(values):
        "هل تُقسّم القائمة إلى مجموعتين متساويتي المجموع؟"
        values = [int(v) for v in values]
        total = sum(values)
        if total % 2 != 0:
                return False
        return subset_sum_exists(values, total // 2)


def closest_subset_sum(values, target):
        "أقرب مجموع مجموعة جزئية إلى الهدف من الأسفل."
        values = [int(v) for v in values]
        target = int(target)
        reachable = {0}
        for value in values:
                reachable |= {r + value for r in reachable if r + value <= target}
        return max(reachable)


__all__ = [
        "subset_sum_exists", "subset_sum_pairs",
        "subset_sum_count", "can_partition_equal", "closest_subset_sum",
]
