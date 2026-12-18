"""luna_protein_intake — تناول البروتين.

تتبع البروتين اليومي من المصادر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PROTEIN_PER_100G = {
    "chicken": 31.0,
    "beef": 26.0,
    "eggs": 13.0,
    "lentils": 9.0,
    "tofu": 8.0,
}


def protein_grams(food, grams):
        "بروتين الكمية."
        if food not in PROTEIN_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(PROTEIN_PER_100G[food] * grams / 100.0, 1)


def daily_intake(portions):
        "إجمالي اليوم."
        if not isinstance(portions, dict):
                raise ValueError("portions must be dict")
        total = 0.0
        for food, grams in portions.items():
                total += protein_grams(food, grams)
        return round(total, 1)


def meets_target(total, weight_kg, factor=1.6):
        "هل يحقق الهدف؟"
        total = float(total)
        weight_kg = float(weight_kg)
        factor = float(factor)
        if total < 0 or weight_kg <= 0 or factor <= 0:
                raise ValueError("bad input")
        return total >= weight_kg * factor


def top_sources(portions, n=2):
        "أفضل المصادر."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        if not isinstance(portions, dict) or not portions:
                raise ValueError("portions must be non-empty dict")
        ranked = []
        for food, grams in portions.items():
                ranked.append((food, protein_grams(food, grams)))
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [food for food, _ in ranked[:n]]


def deficit(total, weight_kg, factor=1.6):
        "النقص عن الهدف."
        total = float(total)
        weight_kg = float(weight_kg)
        factor = float(factor)
        if total < 0 or weight_kg <= 0 or factor <= 0:
                raise ValueError("bad input")
        target = weight_kg * factor
        return round(max(target - total, 0.0), 1)


__all__ = [
    "PROTEIN_PER_100G", "protein_grams", "daily_intake",
    "meets_target", "top_sources", "deficit",
]
