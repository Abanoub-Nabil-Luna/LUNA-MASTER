"""luna_dinner_rotation — تدوير العشاء.

جدولة عشاء أسبوعية متنوعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CUISINE_OF = {
    "pasta": "italian",
    "curry": "indian",
    "stirfry": "asian",
    "grill": "mediterranean",
    "soup": "mediterranean",
    "tacos": "mexican",
}


def rotate(mains, days=7):
        "جدولة بالتناوب."
        mains = list(mains)
        days = int(days)
        if not mains:
                raise ValueError("empty mains")
        if days <= 0:
                raise ValueError("days must be positive")
        return [mains[day % len(mains)] for day in range(days)]


def repeat_gap(mains):
        "أصغر فجوة بين تكرار نفس الطبق (None إن لم يتكرر)."
        last_seen = {}
        best = None
        for index, main in enumerate(mains):
                if main in last_seen:
                    gap = index - last_seen[main]
                    if best is None or gap < best:
                        best = gap
                last_seen[main] = index
        return best


def cuisine_balance(menus):
        "عدد الأطباق لكل مطبخ."
        counts = {}
        for menu in menus:
                if menu not in CUISINE_OF:
                        raise KeyError("unknown dish: " + str(menu))
                cuisine = CUISINE_OF[menu]
                counts[cuisine] = counts.get(cuisine, 0) + 1
        return counts


def portion_flag(calories):
        "تصنيف حصة العشاء."
        calories = float(calories)
        if calories < 0:
                raise ValueError("negative calories")
        if calories < 400:
                return "light"
        if calories <= 700:
                return "moderate"
        return "heavy"


def leftover_plan(servings, days):
        "هل تكفي البقايا؟"
        servings = int(servings)
        days = int(days)
        if servings < 0 or days < 0:
                raise ValueError("negative values")
        return servings >= days


__all__ = [
    "CUISINE_OF", "rotate", "repeat_gap",
    "cuisine_balance", "portion_flag", "leftover_plan",
]
