"""luna_expense_split — تقسيم المصروفات.

تقسيم المصروفات بين الأصدقاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def equal_split(total, people):
        "تقسيم متساوٍ."
        total = float(total)
        people = int(people)
        if total < 0 or people <= 0:
                raise ValueError("bad input")
        return round(total / people, 2)


def per_person_shares(total, weights):
        "تقسيم بالأوزان."
        total = float(total)
        if total < 0:
                raise ValueError("negative total")
        if not isinstance(weights, dict) or not weights:
                raise ValueError("weights must be non-empty dict")
        weight_sum = sum(weights.values())
        if weight_sum <= 0:
                raise ValueError("weights must sum positive")
        return {name: round(total * w / weight_sum, 2) for name, w in weights.items()}


def balances(shares, paid):
        "أرصدة التسوية."
        if not isinstance(shares, dict) or not isinstance(paid, dict):
                raise ValueError("shares and paid must be dict")
        if set(shares) != set(paid):
                raise ValueError("same people required")
        return {name: round(paid[name] - shares[name], 2) for name in shares}


def settlement(balances_map):
        "تسويات مقترحة."
        if not isinstance(balances_map, dict):
                raise ValueError("balances must be dict")
        debtors = sorted((n, b) for n, b in balances_map.items() if b < 0)
        creditors = sorted(((n, b) for n, b in balances_map.items() if b > 0), key=lambda p: (-p[1], p[0]))
        transfers = []
        i = j = 0
        while i < len(debtors) and j < len(creditors):
                name_d, b_d = debtors[i]
                name_c, b_c = creditors[j]
                amount = min(-b_d, b_c)
                transfers.append({"from": name_d, "to": name_c, "amount": round(amount, 2)})
                debtors[i] = (name_d, b_d + amount)
                creditors[j] = (name_c, b_c - amount)
                if abs(debtors[i][1]) < 0.01:
                        i += 1
                if abs(creditors[j][1]) < 0.01:
                        j += 1
        return transfers


__all__ = [
    "equal_split", "per_person_shares", "balances",
    "settlement",
]
