"""luna_potassium_foods — أطعمة البوتاسيوم.

البوتاسيوم في الأغذية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

K_MG_PER_100G = {
    "banana": 358.0,
    "potato": 421.0,
    "avocado": 485.0,
    "spinach": 558.0,
    "white_beans": 561.0,
    "orange": 181.0,
}


def potassium_mg(food, grams):
        "بوتاسيوم الكمية."
        if food not in K_MG_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(K_MG_PER_100G[food] * grams / 100.0, 1)


def daily_total(foods):
        "إجمالي اليوم."
        if not isinstance(foods, dict) or not foods:
                raise ValueError("foods must be non-empty dict")
        total = 0.0
        for food, grams in foods.items():
                total += potassium_mg(food, grams)
        return round(total, 1)


def target_check(total, target=3500.0):
        "فحص الهدف."
        total = float(total)
        target = float(target)
        if total < 0 or target <= 0:
                raise ValueError("bad input")
        return {
            "pct": round(min(total / target * 100.0, 100.0), 1),
            "met": total >= target,
            "gap": round(max(target - total, 0.0), 1),
        }


def banana_equivalent(total_mg):
        "مكافئ الموز."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative total")
        return round(total_mg / (K_MG_PER_100G["banana"] * 1.2), 2)


def ranked_sources():
        "المصادر مرتبة."
        return sorted(K_MG_PER_100G.items(), key=lambda pair: (-pair[1], pair[0]))


__all__ = [
    "K_MG_PER_100G", "potassium_mg", "daily_total",
    "target_check", "banana_equivalent", "ranked_sources",
]
