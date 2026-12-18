"""luna_kitchen_inventory — مخزون المطبخ.

تتبع المواد الغذائية وكمياتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def add_item(inventory, item, quantity, unit="kg"):
        "إضافة مادة للمخزون."
        if not isinstance(inventory, dict):
                raise ValueError("inventory must be dict")
        if not item:
                raise ValueError("item required")
        quantity = float(quantity)
        if quantity < 0:
                raise ValueError("negative quantity")
        current = inventory.get(item, {"quantity": 0.0, "unit": unit})
        inventory[item] = {
            "quantity": round(current["quantity"] + quantity, 3),
            "unit": unit,
        }
        return inventory[item]


def consume(inventory, item, quantity):
        "خصم كمية مستهلكة."
        if item not in inventory:
                raise KeyError("unknown item")
        quantity = float(quantity)
        if quantity < 0:
                raise ValueError("negative quantity")
        if inventory[item]["quantity"] < quantity:
                raise ValueError("insufficient quantity")
        inventory[item]["quantity"] = round(inventory[item]["quantity"] - quantity, 3)
        return inventory[item]["quantity"]


def depleted_items(inventory):
        "المواد النافدة."
        if not isinstance(inventory, dict):
                raise ValueError("inventory must be dict")
        return sorted(item for item, info in inventory.items() if info["quantity"] <= 0)


def shopping_list(inventory, minimums):
        "قائمة الشراء حسب الحدود الدنيا."
        if not isinstance(minimums, dict):
                raise ValueError("minimums must be dict")
        needs = {}
        for item, minimum in minimums.items():
                have = inventory.get(item, {"quantity": 0.0})["quantity"]
                need = round(max(float(minimum) - have, 0.0), 3)
                if need > 0:
                        needs[item] = need
        return needs


def inventory_value(inventory, prices):
        "قيمة المخزون بالمال."
        if not isinstance(prices, dict):
                raise ValueError("prices must be dict")
        total = 0.0
        for item, info in inventory.items():
                if item not in prices:
                        raise KeyError("no price for: " + str(item))
                total += info["quantity"] * float(prices[item])
        return round(total, 2)


__all__ = [
    "add_item", "consume", "depleted_items",
    "shopping_list", "inventory_value",
]
