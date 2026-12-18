"""luna_omega3_foods — أطعمة أوميغا 3.

مصادر أوميغا 3 والهدف الأسبوعي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

OMEGA3_G_PER_100 = {
    "salmon": 2.3,
    "sardines": 1.5,
    "mackerel": 2.6,
    "walnuts": 9.1,
    "chia": 17.8,
    "flaxseed": 22.8,
}

WEEKLY_TARGET_G = 7.0


def omega3_g(food, grams):
        "جرامات أوميغا 3 لكمية طعام."
        if food not in OMEGA3_G_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(OMEGA3_G_PER_100[food] * grams / 100, 2)


def weekly_progress(total_g):
        "تقدم الهدف الأسبوعي."
        total_g = float(total_g)
        if total_g < 0:
                raise ValueError("negative value")
        return int(round(min(total_g / WEEKLY_TARGET_G * 100, 100.0)))


def fish_servings(entries):
        "عدد حصص الأسماك (100 جم) في الأسبوع."
        count = 0.0
        for food, grams in entries:
            if food in ("salmon", "sardines", "mackerel"):
                count += float(grams) / 100
        return round(count, 1)


def weekly_verdict(total_g):
        "حكم الأسبوع."
        total_g = float(total_g)
        if total_g < 0:
                raise ValueError("negative value")
        if total_g >= WEEKLY_TARGET_G:
            return "met"
        if total_g >= WEEKLY_TARGET_G / 2:
            return "partial"
        return "low"


def source_class(food):
        "مصدر بحري أم نباتي."
        if food not in OMEGA3_G_PER_100:
                raise KeyError("unknown food")
        marine = ("salmon", "sardines", "mackerel")
        return "marine" if food in marine else "plant"


__all__ = [
    "OMEGA3_G_PER_100", "WEEKLY_TARGET_G", "omega3_g",
    "weekly_progress", "fish_servings", "weekly_verdict", "source_class",
]
