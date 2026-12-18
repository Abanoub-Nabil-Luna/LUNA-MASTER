"""luna_magnesium_foods — أطعمة الماغنيسيوم.

الماغنيسيوم في الأغذية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MG_MG_PER_100G = {
    "pumpkin_seeds": 262.0,
    "spinach": 79.0,
    "dark_chocolate": 228.0,
    "cashews": 292.0,
    "black_beans": 70.0,
    "avocado": 29.0,
}


def magnesium_mg(food, grams):
        "ماغنيسيوم الكمية."
        if food not in MG_MG_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(MG_MG_PER_100G[food] * grams / 100.0, 1)


def daily_total(foods):
        "إجمالي اليوم."
        if not isinstance(foods, dict) or not foods:
                raise ValueError("foods must be non-empty dict")
        total = 0.0
        for food, grams in foods.items():
                total += magnesium_mg(food, grams)
        return round(total, 1)


def rda_check(total, sex):
        "فحص الاحتياج."
        total = float(total)
        if total < 0:
                raise ValueError("negative total")
        if sex == "male":
            target = 400.0
        elif sex == "female":
            target = 310.0
        else:
            raise ValueError("unknown sex")
        return {
            "target": target,
            "pct": round(min(total / target * 100.0, 100.0), 1),
            "met": total >= target,
        }


def top_foods(n=3):
        "أغنى الأطعمة."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        ranked = sorted(MG_MG_PER_100G.items(), key=lambda pair: (-pair[1], pair[0]))
        return [food for food, _ in ranked[:n]]


def serving_to_rda(food, sex):
        "حصص 100غ للوصول للاحتياج."
        if food not in MG_MG_PER_100G:
                raise KeyError("unknown food")
        if sex == "male":
            target = 400.0
        elif sex == "female":
            target = 310.0
        else:
            raise ValueError("unknown sex")
        import math
        return int(math.ceil(target / MG_MG_PER_100G[food]))


__all__ = [
    "MG_MG_PER_100G", "magnesium_mg", "daily_total",
    "rda_check", "top_foods", "serving_to_rda",
]
