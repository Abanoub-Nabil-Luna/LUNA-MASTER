"""luna_snack_smart — وجبات خفيفة ذكية.

اختيار سناك حسب السعرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SNACKS = {
    "apple": 95,
    "almonds": 170,
    "popcorn": 110,
    "dark_chocolate": 210,
    "carrot_sticks": 50,
    "granola_bar": 130,
    "boiled_egg": 70,
}


def snacks_under(max_calories):
        "سناكات تحت سقف السعرات."
        max_calories = float(max_calories)
        if max_calories < 0:
                raise ValueError("negative calories")
        return sorted(
            name for name, calories in SNACKS.items() if calories <= max_calories
        )


def budget_left(snack_name, daily_budget, used):
        "المتبقي من ميزانية السناك."
        if snack_name not in SNACKS:
                raise KeyError("unknown snack")
        daily_budget = float(daily_budget)
        used = float(used)
        if daily_budget < 0 or used < 0:
                raise ValueError("negative values")
        return round(daily_budget - used - SNACKS[snack_name], 1)


def snack_score(name):
        "درجة السناك (أقل سعرات = أعلى درجة)."
        if name not in SNACKS:
                raise KeyError("unknown snack")
        calories = SNACKS[name]
        if calories <= 100:
                return 3
        if calories <= 150:
                return 2
        return 1


def combo_calories(names):
        "سعرات مجموعة سناكات."
        return sum(SNACKS[name] for name in names)


def smart_pick(max_calories, prefer="lightest"):
        "أفضل اختيار ضمن السقف."
        candidates = snacks_under(max_calories)
        if not candidates:
                return None
        if prefer == "lightest":
                return min(candidates, key=lambda name: SNACKS[name])
        if prefer == "tastiest":
                return max(candidates, key=lambda name: SNACKS[name])
        raise ValueError("unknown preference")


__all__ = [
    "SNACKS", "snacks_under", "budget_left",
    "snack_score", "combo_calories", "smart_pick",
]
