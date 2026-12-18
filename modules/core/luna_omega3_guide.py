"""luna_omega3_guide — دليل أوميغا 3.

أوميغا 3 في الأغذية والجرعات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

OMEGA3_G_PER_100G = {
    "salmon": 2.3,
    "sardines": 1.5,
    "mackerel": 2.6,
    "walnuts": 9.1,
    "chia": 17.8,
    "flaxseed": 22.8,
}


def omega3_g(food, grams):
        "أوميغا 3 للكمية."
        if food not in OMEGA3_G_PER_100G:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(OMEGA3_G_PER_100G[food] * grams / 100.0, 2)


def weekly_target(total, target=7.0):
        "فحص الهدف الأسبوعي."
        total = float(total)
        target = float(target)
        if total < 0 or target <= 0:
                raise ValueError("bad input")
        return {
            "pct": round(min(total / target * 100.0, 100.0), 1),
            "met": total >= target,
        }


def fish_servings(fish, target=7.0):
        "حصص السمك أسبوعيًا (150غ)."
        if fish not in OMEGA3_G_PER_100G:
                raise KeyError("unknown fish")
        target = float(target)
        if target <= 0:
                raise ValueError("target must be positive")
        per_serving = OMEGA3_G_PER_100G[fish] * 1.5
        import math
        return int(math.ceil(target / per_serving))


def plant_vs_sea():
        "مصادر نباتية وبحرية."
        sea = ["salmon", "sardines", "mackerel"]
        plants = [f for f in sorted(OMEGA3_G_PER_100G) if f not in sea]
        return {"sea": sorted(sea), "plant": plants}


def richest():
        "أغنى مصدر."
        return max(OMEGA3_G_PER_100G.items(), key=lambda pair: pair[1])[0]


__all__ = [
    "OMEGA3_G_PER_100G", "omega3_g", "weekly_target",
    "fish_servings", "plant_vs_sea", "richest",
]
