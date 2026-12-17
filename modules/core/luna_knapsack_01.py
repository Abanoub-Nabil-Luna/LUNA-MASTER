"""luna_knapsack_01 — حقيبة الظهر 0/1.

أفضل قيمة مع الأغراض. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def knapsack_01(weights, values, capacity):
        "أفضل قيمة بأغراض لا تُقطع."
        weights = [int(w) for w in weights]
        values = [int(v) for v in values]
        capacity = int(capacity)
        if capacity < 0 or len(weights) != len(values):
                raise ValueError("bad input")
        table = [0] * (capacity + 1)
        for weight, value in zip(weights, values):
                for cap in range(capacity, weight - 1, -1):
                        candidate = table[cap - weight] + value
                        if candidate > table[cap]:
                                table[cap] = candidate
        return table[capacity]


def knapsack_01_items(weights, values, capacity):
        "أفضل قيمة مع قائمة الأغراض المختارة (فهارسها)."
        weights = [int(w) for w in weights]
        values = [int(v) for v in values]
        capacity = int(capacity)
        count = len(weights)
        table = [[0] * (capacity + 1) for _ in range(count + 1)]
        for index in range(1, count + 1):
                weight = weights[index - 1]
                value = values[index - 1]
                for cap in range(capacity + 1):
                        table[index][cap] = table[index - 1][cap]
                        if weight <= cap:
                                candidate = table[index - 1][cap - weight] + value
                                if candidate > table[index][cap]:
                                        table[index][cap] = candidate
        picked = []
        cap = capacity
        for index in range(count, 0, -1):
                if table[index][cap] != table[index - 1][cap]:
                        picked.append(index - 1)
                        cap -= weights[index - 1]
        picked.reverse()
        return table[count][capacity], picked


def knapsack_fractional_max(weights, values, capacity):
        "حدود 0/1 فقط: أعلى قيمة مع سماح بتكرار لا — هذا مستمر هنا بالتقريب."
        weights = [float(w) for w in weights]
        values = [float(v) for v in values]
        capacity = float(capacity)
        if capacity < 0:
                raise ValueError("bad capacity")
        pairs = sorted(zip(weights, values), key=lambda p: (p[1] / p[0]) if p[0] else float("inf"), reverse=True)
        total = 0.0
        left = capacity
        for weight, value in pairs:
                if weight <= 0:
                        total += value
                        continue
                if left <= 0:
                        break
                take = min(left, weight)
                total += value * (take / weight)
                left -= take
        return round(total, 8)


def subset_weight_possible(weights, target):
        "هل توجد مجموعة أوزان تساوي الهدف؟"
        weights = [int(w) for w in weights]
        target = int(target)
        reachable = {0}
        for weight in weights:
                reachable |= {value + weight for value in reachable if value + weight <= target}
        return target in reachable


__all__ = [
        "knapsack_01", "knapsack_01_items",
        "knapsack_fractional_max", "subset_weight_possible",
]
