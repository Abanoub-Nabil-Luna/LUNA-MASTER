"""luna_overnight_oats — شوفان الليل.

تحضير الشوفان المُنقَع ليلًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

OATS_TO_MILK = 0.5
CHIA_SPOON_PER_CUP = 1.0


def oats_for_servings(servings):
        "كمية الشوفان بالكوب."
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        return round(servings * 0.5, 2)


def milk_for_servings(servings):
        "كمية الحليب بالكوب."
        oats = oats_for_servings(servings)
        return round(oats / OATS_TO_MILK, 2)


def chia_spoons(servings):
        "ملاعق الشيا."
        oats = oats_for_servings(servings)
        return round(oats * CHIA_SPOON_PER_CUP, 1)


def soak_hours():
        "ساعات النقع الموصى بها."
        return 8


def jar_order():
        "ترتيب طبقات البرطمان."
        return ["milk", "oats", "chia", "toppings"]


def ready_check(hours_soaked):
        "هل جهز الشوفان؟"
        hours_soaked = float(hours_soaked)
        if hours_soaked < 0:
                raise ValueError("negative hours")
        return hours_soaked >= soak_hours()


__all__ = [
    "OATS_TO_MILK", "CHIA_SPOON_PER_CUP", "oats_for_servings",
    "milk_for_servings", "chia_spoons", "soak_hours",
    "jar_order", "ready_check",
]
