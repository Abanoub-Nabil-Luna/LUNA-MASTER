"""luna_coin_paths — مسارات العملات.

عدّ المسارات بمبالغ مستهدفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def coin_paths_count(coins, amount):
        "عدد طرق تكوين المبلغ (ترتيب العملات لا يهم)."
        coins = [int(c) for c in coins if int(c) > 0]
        amount = int(amount)
        if amount < 0:
                return 0
        table = [1] + [0] * amount
        for coin in sorted(set(coins)):
                for value in range(coin, amount + 1):
                        table[value] += table[value - coin]
        return table[amount]


def coin_paths_list(coins, amount, limit=50):
        "أول تكوينات فريدة ممكنة."
        coins = sorted({int(c) for c in coins if int(c) > 0}, reverse=True)
        amount = int(amount)
        paths = []

        def walk(start_index, remaining, picked):
                if len(paths) >= limit:
                        return
                if remaining == 0:
                        entry = sorted(picked)
                        if entry not in paths:
                                paths.append(entry)
                        return
                for index in range(start_index, len(coins)):
                        coin = coins[index]
                        if coin > remaining:
                                continue
                        picked.append(coin)
                        walk(index, remaining - coin, picked)
                        picked.pop()

        walk(0, amount, [])
        return paths


def coin_change_min_paths(coins, amount):
        "أقل عدد عملات مع تكوين، أو None."
        coins = [int(c) for c in coins if int(c) > 0]
        amount = int(amount)
        if amount < 0:
                return None
        table = [0] + [float("inf")] * amount
        choice = [None] * (amount + 1)
        for value in range(1, amount + 1):
                for coin in coins:
                        if coin <= value and table[value - coin] + 1 < table[value]:
                                table[value] = table[value - coin] + 1
                                choice[value] = coin
        if table[amount] == float("inf"):
                return None
        picked = []
        value = amount
        while value:
                picked.append(choice[value])
                value -= choice[value]
        return sorted(picked)


def coin_grid_paths(rows, cols):
        "مسارات جمع عملات في شبكة (العد الديناميكي)."
        rows = int(rows)
        cols = int(cols)
        if rows <= 0 or cols <= 0:
                return 0
        row = [1] * cols
        for _ in range(1, rows):
                for col in range(1, cols):
                        row[col] += row[col - 1]
        return row[-1]


__all__ = [
        "coin_paths_count", "coin_paths_list",
        "coin_change_min_paths", "coin_grid_paths",
]
