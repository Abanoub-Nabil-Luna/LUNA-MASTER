"""luna_grocery_list — قائمة مشتريات.

قائمة مشتريات مع تجميع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class GroceryList:
        "قائمة مشتريات بكميات."

        def __init__(self):
                self.items = {}

        def add(self, item, quantity=1):
                "يضيف عنصرًا أو يزيد كميته."
                item = str(item)
                quantity = float(quantity)
                if quantity <= 0:
                        raise ValueError("quantity must be positive")
                self.items[item] = self.items.get(item, 0) + quantity

        def remove(self, item):
                "يزيل عنصرًا."
                if item not in self.items:
                        raise KeyError("unknown item")
                del self.items[item]

        def total_items(self):
                "عدد أنواع العناصر."
                return len(self.items)

        def merged_with(self, other):
                "يدمج قائمتين."
                merged = GroceryList()
                for item, quantity in self.items.items():
                        merged.add(item, quantity)
                for item, quantity in other.items.items():
                        merged.add(item, quantity)
                return merged

        def sorted_items(self):
                "العناصر مرتبة أبجديًا."
                return sorted(self.items.items())


def estimate_cost(items, prices):
        "يقدّر تكلفة القائمة."
        total = 0.0
        missing = []
        for item, quantity in items:
                if item not in prices:
                        missing.append(item)
                        continue
                total += prices[item] * quantity
        if missing:
                raise KeyError("missing prices for " + ", ".join(sorted(missing)))
        return round(total, 2)


def categorize(items, categories):
        "يجمّع العناصر حسب فئات."
        grouped = {}
        for item, quantity in items:
                category = categories.get(item, "other")
                grouped.setdefault(category, []).append(item)
        return {category: sorted(members) for category, members in grouped.items()}


__all__ = ["GroceryList", "estimate_cost", "categorize"]
