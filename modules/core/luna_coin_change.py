"""luna_coin_change — تغيير العملات.

أقل عدد عملات وعدّاد التركيبات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def min_coins(coins, amount):
        "أقل عدد عملات لمبلغ، أو -1 إن استحال."
        coins = sorted({int(c) for c in coins if int(c) > 0}, reverse=True)
        amount = int(amount)
        if amount < 0:
                return -1
        if amount == 0:
                return 0
        infinity = amount + 1
        table = [0] + [infinity] * amount
        for value in range(1, amount + 1):
                for coin in coins:
                        if coin <= value and table[value - coin] + 1 < table[value]:
                                table[value] = table[value - coin] + 1
        return table[amount] if table[amount] <= amount else -1


def min_coins_solution(coins, amount):
        "أقل عدد عملات مع القائمة نفسها."
        coins = sorted({int(c) for c in coins if int(c) > 0}, reverse=True)
        amount = int(amount)
        if amount < 0:
                return None
        infinity = amount + 1
        table = [0] + [infinity] * amount
        choice = [-1] * (amount + 1)
        for value in range(1, amount + 1):
                for coin in coins:
                        if coin <= value and table[value - coin] + 1 < table[value]:
                                table[value] = table[value - coin] + 1
                                choice[value] = coin
        if table[amount] > amount:
                return None
        picked = []
        value = amount
        while value > 0:
                coin = choice[value]
                picked.append(coin)
                value -= coin
        return picked


def count_ways(coins, amount):
        "عدد التركيبات بترتيب العملات لا يهم."
        coins = [int(c) for c in coins if int(c) > 0]
        amount = int(amount)
        table = [1] + [0] * amount
        for coin in coins:
                for value in range(coin, amount + 1):
                        table[value] += table[value - coin]
        return table[amount]


def count_sequences(coins, amount):
        "عدد المتتاليات بترتيب العملات يهم."
        coins = [int(c) for c in coins if int(c) > 0]
        amount = int(amount)
        table = [1] + [0] * amount
        for value in range(1, amount + 1):
                for coin in coins:
                        if coin <= value:
                                table[value] += table[value - coin]
        return table[amount]


__all__ = [
        "min_coins", "min_coins_solution",
        "count_ways", "count_sequences",
]
