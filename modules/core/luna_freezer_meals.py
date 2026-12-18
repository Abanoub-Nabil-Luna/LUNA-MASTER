"""luna_freezer_meals — وجبات المجمّد.

إدارة وجبات الفريزر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FREEZER_MONTHS = {
    "soup": 3,
    "cooked_meat": 3,
    "cooked_rice": 1,
    "bread": 2,
    "pizza_dough": 2,
    "berries": 6,
}


def shelf_life(item):
        "عمر التجميد بالأشهر."
        if item not in FREEZER_MONTHS:
                raise KeyError("unknown item")
        return FREEZER_MONTHS[item]


def expiry_months(frozen_month, item):
        "شهر انتهاء التجميد."
        frozen_month = int(frozen_month)
        if not 1 <= frozen_month <= 12:
                raise ValueError("month out of range")
        return (frozen_month - 1 + shelf_life(item)) % 12 + 1


def defrost_hours(weight_kg):
        "ساعات التذويب في الثلاجة (5 ساعات/كجم)."
        weight_kg = float(weight_kg)
        if weight_kg <= 0:
                raise ValueError("weight must be positive")
        return round(weight_kg * 5, 1)


def portion_tracking(inventory):
        "جرد المجمّد {صنف: عدد}."
        if not isinstance(inventory, dict):
                raise TypeError("inventory must be a dict")
        total = 0
        for item, count in inventory.items():
                shelf_life(item)
                count = int(count)
                if count < 0:
                        raise ValueError("negative count")
                total += count
        return total


def oldest_first(inventory, dates):
        "ترتيب الأصناف بالأقدمية."
        if set(inventory) != set(dates):
                raise ValueError("inventory and dates must match")
        return sorted(inventory, key=lambda item: (dates[item], item))


__all__ = [
    "FREEZER_MONTHS", "shelf_life", "expiry_months",
    "defrost_hours", "portion_tracking", "oldest_first",
]
