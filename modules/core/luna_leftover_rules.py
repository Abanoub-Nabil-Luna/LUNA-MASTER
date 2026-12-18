"""luna_leftover_rules — قواعد بقايا الطعام.

مدة حفظ البقايا وطرق إعادة التسخين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FRIDGE_DAYS = {
    "cooked_rice": 4,
    "soup": 3,
    "grilled_meat": 4,
    "cooked_veg": 3,
    "pizza": 4,
}


def max_fridge_days(food):
        "أقصى أيام حفظ بالثلاجة."
        if food not in FRIDGE_DAYS:
                raise KeyError("unknown food")
        return FRIDGE_DAYS[food]


def still_good(food, days):
        "هل البقايا صالحة؟"
        days = int(days)
        if days < 0:
                raise ValueError("negative days")
        return days <= max_fridge_days(food)


def reheat_temp_c():
        "درجة إعادة التسخين."
        return 74.0


def reheat_ways(food):
        "طرق إعادة التسخين المناسبة."
        ways = {
            "soup": ["stove", "microwave"],
            "pizza": ["oven", "pan"],
            "cooked_rice": ["microwave", "stove"],
            "grilled_meat": ["oven", "pan"],
            "cooked_veg": ["microwave", "pan"],
        }
        if food not in ways:
                if food in FRIDGE_DAYS:
                        return ["microwave"]
                raise KeyError("unknown food")
        return list(ways[food])


def discard_report(food, days):
        "تقرير الحالة."
        ok = still_good(food, days)
        limit = max_fridge_days(food)
        return {
            "food": food,
            "days": days,
            "limit": limit,
            "status": "keep" if ok else "discard",
        }


__all__ = [
    "FRIDGE_DAYS", "max_fridge_days", "still_good",
    "reheat_temp_c", "reheat_ways", "discard_report",
]
