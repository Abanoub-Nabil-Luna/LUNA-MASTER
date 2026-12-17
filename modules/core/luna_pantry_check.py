"""luna_pantry_check — جرد المؤونة.

فحص المخزون المنزلي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Pantry:
        "جرد مؤونة بكميات."

        def __init__(self):
                self.stock = {}

        def add(self, item, quantity):
                "يضيف كمية."
                item = str(item)
                quantity = float(quantity)
                if quantity <= 0:
                        raise ValueError("quantity must be positive")
                self.stock[item] = self.stock.get(item, 0) + quantity

        def take(self, item, quantity):
                "يسحب كمية؛ يرفع خطأ إن لم تكف."
                if item not in self.stock:
                        raise KeyError("unknown item")
                quantity = float(quantity)
                if quantity <= 0:
                        raise ValueError("quantity must be positive")
                if self.stock[item] < quantity:
                        raise ValueError("insufficient stock")
                self.stock[item] -= quantity
                if self.stock[item] == 0:
                        del self.stock[item]

        def has_enough(self, item, needed):
                "هل الكمية تكفي؟"
                return self.stock.get(item, 0) >= needed

        def low_stock(self, threshold):
            "العناصر تحت العتبة."
            return sorted(item for item, quantity in self.stock.items() if quantity < threshold)

        def can_cook(self, recipe):
                "هل المكونات تكفي لوصفة؟"
                missing = [item for item, quantity in recipe.items() if not self.has_enough(item, quantity)]
                return not missing, sorted(missing)


__all__ = ["Pantry"]
