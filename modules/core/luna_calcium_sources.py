"""luna_calcium_sources — مصادر الكالسيوم.

الكالسيوم في الأغذية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CALCIUM_MG_PER_100G = {
    "milk": 125.0,
    "yogurt": 110.0,
    "cheese": 721.0,
    "sardines": 382.0,
    "kale": 150.0,
    "almonds": 269.0,
}


def calcium_mg(food, grams):
        "كالسيوم الكمية."
        if food not in CALCIUM_MG_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(CALCIUM_MG_PER_100G[food] * grams / 100.0, 1)


def daily_target_check(total, age):
        "فحص الهدف اليومي."
        total = float(total)
        age = int(age)
        if total < 0 or age <= 0:
                raise ValueError("bad input")
        if age <= 18:
            target = 1300.0
        elif age <= 50:
            target = 1000.0
        else:
            target = 1200.0
        return {
            "target": target,
            "pct": round(min(total / target * 100.0, 100.0), 1),
            "met": total >= target,
        }


def dairy_and_non_dairy():
        "مصادر ألبان وغير ألبان."
        dairy = ["milk", "yogurt", "cheese", "sardines"]
        non = [f for f in sorted(CALCIUM_MG_PER_100G) if f not in dairy]
        return {"dairy": sorted(dairy), "non_dairy": non}


def top_source():
        "أغنى مصدر."
        return max(CALCIUM_MG_PER_100G.items(), key=lambda pair: pair[1])[0]


def servings_to_target(food, age):
        "عدد الحصص (100غ) للوصول للهدف."
        if food not in CALCIUM_MG_PER_100G:
                raise KeyError("unknown food")
        age = int(age)
        if age <= 0:
                raise ValueError("age must be positive")
        if age <= 18:
            target = 1300.0
        elif age <= 50:
            target = 1000.0
        else:
            target = 1200.0
        import math
        return int(math.ceil(target / CALCIUM_MG_PER_100G[food]))


__all__ = [
    "CALCIUM_MG_PER_100G", "calcium_mg", "daily_target_check",
    "dairy_and_non_dairy", "top_source", "servings_to_target",
]
