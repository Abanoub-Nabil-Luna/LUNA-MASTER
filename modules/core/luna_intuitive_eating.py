"""luna_intuitive_eating — الأكل البديهي.

مقياس الجوع والشبع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hunger_label(hunger_scale):
        "تسمية مقياس الجوع (1-10)."
        hunger_scale = int(hunger_scale)
        if not 1 <= hunger_scale <= 10:
                raise ValueError("scale out of range")
        if hunger_scale <= 2:
                return "starving"
        if hunger_scale <= 4:
                return "hungry"
        if hunger_scale <= 6:
                return "neutral"
        if hunger_scale <= 8:
                return "satisfied"
        return "overfull"


def eat_now_decision(hunger_scale):
        "هل الأكل مناسب الآن؟"
        hunger_scale = int(hunger_scale)
        if not 1 <= hunger_scale <= 10:
                raise ValueError("scale out of range")
        return 2 <= hunger_scale <= 6


def fullness_delta(before, after):
        "التغير في الشبع."
        before = int(before)
        after = int(after)
        if not 1 <= before <= 10 or not 1 <= after <= 10:
                raise ValueError("scale out of range")
        return after - before


def portion_by_hunger(hunger_scale, base_grams):
        "حصة مقترحة حسب الجوع."
        hunger_scale = int(hunger_scale)
        base_grams = float(base_grams)
        if not 1 <= hunger_scale <= 10 or base_grams <= 0:
                raise ValueError("invalid values")
        factor = {1: 1.3, 2: 1.3, 3: 1.1, 4: 1.0, 5: 0.8, 6: 0.6}.get(hunger_scale, 0.4)
        return int(round(base_grams * factor))


def mindful_pause(elapsed_minutes, bites):
        "هل يحتاج وقفًا واعيًا؟ (أكل سريع)"
        elapsed_minutes = float(elapsed_minutes)
        bites = int(bites)
        if elapsed_minutes < 0 or bites < 0:
                raise ValueError("negative values")
        if bites == 0:
                return False
        return elapsed_minutes / bites < 1.0


__all__ = [
    "hunger_label", "eat_now_decision", "fullness_delta",
    "portion_by_hunger", "mindful_pause",
]
