"""luna_egg_recipes — وصفات البيض.

دقائق طهي البيض بالطرق المختلفة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

BOIL_MINUTES = {
    "soft": 6,
    "medium": 9,
    "hard": 12,
}

OMELETTE_MINUTES = 5
POACHED_MINUTES = 3


def boil_minutes(done):
        "دقائق سلق البيض."
        if done not in BOIL_MINUTES:
                raise KeyError("unknown doneness")
        return BOIL_MINUTES[done]


def omelette_minutes(eggs):
        "دقائق الأومليت."
        eggs = int(eggs)
        if eggs <= 0:
                raise ValueError("eggs must be positive")
        return OMELETTE_MINUTES + (eggs - 1)


def poached_minutes():
        "دقائق البيض المسلوق المقول."
        return POACHED_MINUTES


def scramble_minutes(eggs, low_heat=False):
        "دقائق البيض المخفوق."
        eggs = int(eggs)
        if eggs <= 0:
                raise ValueError("eggs must be positive")
        base = 7
        if low_heat:
                base += 3
        return base + (eggs - 1) // 2


def egg_day_plan(eggs_per_day, days):
        "خطة بيض الأسبوع."
        eggs_per_day = int(eggs_per_day)
        days = int(days)
        if eggs_per_day <= 0 or days <= 0:
                raise ValueError("bad plan")
        return {
            "eggs": eggs_per_day * days,
            "dozens": round(eggs_per_day * days / 12, 2),
        }


__all__ = [
    "BOIL_MINUTES", "OMELETTE_MINUTES", "POACHED_MINUTES",
    "boil_minutes", "omelette_minutes", "poached_minutes",
    "scramble_minutes", "egg_day_plan",
]
