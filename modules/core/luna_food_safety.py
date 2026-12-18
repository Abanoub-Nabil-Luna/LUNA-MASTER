"""luna_food_safety — سلامة الطعام.

درجات حفظ الطعام الآمنة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DANGER_ZONE_C = (5.0, 60.0)
FRIDGE_MAX_C = 5.0
FREEZER_MAX_C = -18.0


def is_danger_zone(celsius):
        "هل درجة الحرارة في منطقة الخطر؟"
        celsius = float(celsius)
        return DANGER_ZONE_C[0] < celsius < DANGER_ZONE_C[1]


def storage_check(celsius, mode):
        "فحص طريقة التخزين."
        celsius = float(celsius)
        if mode == "fridge":
                return celsius <= FRIDGE_MAX_C
        if mode == "freezer":
                return celsius <= FREEZER_MAX_C
        if mode == "hot_hold":
                return celsius >= DANGER_ZONE_C[1]
        raise ValueError("unknown mode")


def max_hours_in_danger(hours):
        "فحص ساعات منطقة الخطر."
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        return hours <= 2.0


def cook_done_temp(food):
        "درجة نضج الطعام."
        targets = {
            "chicken": 74.0,
            "beef": 71.0,
            "fish": 63.0,
            "eggs": 71.0,
        }
        if food not in targets:
                raise KeyError("unknown food")
        return targets[food]


def is_fully_cooked(food, celsius):
        "هل نضج الطعام تمامًا؟"
        celsius = float(celsius)
        return celsius >= cook_done_temp(food)


__all__ = [
    "DANGER_ZONE_C", "FRIDGE_MAX_C", "FREEZER_MAX_C",
    "is_danger_zone", "storage_check", "max_hours_in_danger",
    "cook_done_temp", "is_fully_cooked",
]
