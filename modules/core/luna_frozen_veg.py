"""luna_frozen_veg — الخضار المجمدة.

دليل حفظ وطهي الخضار المجمدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FREEZER_MONTHS = {
    "peas": 8,
    "spinach": 6,
    "mixed": 10,
    "broccoli": 8,
}

BOIL_MINUTES = {
    "peas": 3,
    "spinach": 2,
    "mixed": 5,
    "broccoli": 4,
}


def freezer_life_months(veg):
        "مدة حفظ مجمّدًا."
        if veg not in FREEZER_MONTHS:
                raise KeyError("unknown veg")
        return FREEZER_MONTHS[veg]


def boil_minutes(veg):
        "دقائق السلق."
        if veg not in BOIL_MINUTES:
                raise KeyError("unknown veg")
        return BOIL_MINUTES[veg]


def no_thaw_needed(veg):
        "هل يطهى مجمدًا مباشرة؟"
        return veg in BOIL_MINUTES


def cooking_plan(veg, servings):
        "خطة طهي الخضار."
        servings = int(servings)
        if servings <= 0:
                raise ValueError("servings must be positive")
        if veg not in BOIL_MINUTES:
                raise KeyError("unknown veg")
        base = BOIL_MINUTES[veg]
        extra = (servings - 1) // 2
        return {
            "veg": veg,
            "minutes": base + extra,
            "servings": servings,
        }


def vitamin_tip(veg):
        "نصيحة حفظ الفيتامينات."
        if veg not in BOIL_MINUTES:
                raise KeyError("unknown veg")
        if BOIL_MINUTES[veg] <= 3:
                return "steam_better"
        return "quick_boil"


__all__ = [
    "FREEZER_MONTHS", "BOIL_MINUTES", "freezer_life_months",
    "boil_minutes", "no_thaw_needed", "cooking_plan", "vitamin_tip",
]
