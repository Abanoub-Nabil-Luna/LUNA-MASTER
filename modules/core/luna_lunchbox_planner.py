"""luna_lunchbox_planner — مخطط علبة الغداء.

تخطيط علب الأسبوع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ITEMS = {
    "sandwich": 400,
    "pasta": 450,
    "salad": 200,
    "fruit": 80,
    "yogurt_drink": 120,
    "nuts_pack": 160,
    "boiled_egg": 70,
    "veg_sticks": 50,
}


def box_items(main, sides):
        "بناء علبة من طبق رئيسي وجوانب."
        main = str(main)
        if not main:
                raise ValueError("empty main")
        if not isinstance(sides, (list, tuple)):
                raise TypeError("sides must be a list")
        return {"main": main, "sides": list(sides)}


def week_boxes(mains, days=5):
        "توزيع الأطباق على أيام الأسبوع بالتناوب."
        mains = list(mains)
        days = int(days)
        if not mains:
                raise ValueError("empty mains")
        if days <= 0:
                raise ValueError("days must be positive")
        return [{"day": day + 1, "main": mains[day % len(mains)]} for day in range(days)]


def calories_total(items):
        "مجموع سعرات العناصر."
        return sum(ITEMS[item] for item in items)


def balanced_check(items):
        "هل العلبة متوازنة (رئيسي + جانب خفيف)؟"
        try:
            values = [ITEMS[item] for item in items]
        except KeyError:
            return False
        has_main = any(value >= 250 for value in values)
        has_side = any(value < 200 for value in values)
        return has_main and has_side


def prep_count(boxes, prep_batches):
        "عدد العلب لكل دفعة تحضير."
        boxes = int(boxes)
        prep_batches = int(prep_batches)
        if prep_batches <= 0:
                raise ValueError("batches must be positive")
        if boxes < 0:
                raise ValueError("negative boxes")
        return int(-(-boxes // prep_batches))


__all__ = [
    "ITEMS", "box_items", "week_boxes",
    "calories_total", "balanced_check", "prep_count",
]
