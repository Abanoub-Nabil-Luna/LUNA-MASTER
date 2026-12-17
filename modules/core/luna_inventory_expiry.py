"""luna_inventory_expiry — صلاحية المخزون.

تتبع تواريخ انتهاء الصلاحية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from datetime import date


class ExpiryTracker:
        "يتتبع صنفًا وتاريخ انتهائه."

        def __init__(self):
                self.items = {}

        def register(self, name, expiry_date):
                "يسجل صنفًا بتاريخ انتهاء."
                if isinstance(expiry_date, str):
                        expiry_date = date.fromisoformat(expiry_date)
                self.items[str(name)] = expiry_date

        def days_left(self, name, today):
                "الأيام المتبقية لصنف."
                if name not in self.items:
                        raise KeyError("unknown item")
                if isinstance(today, str):
                        today = date.fromisoformat(today)
                return (self.items[name] - today).days

        def expired(self, today):
            "الأصناف المنتهية."
            if isinstance(today, str):
                    today = date.fromisoformat(today)
            return sorted(name for name, expiry in self.items.items() if expiry < today)

        def expiring_within(self, today, days):
                "الأصناف التي تنتهي خلال مدى."
                if isinstance(today, str):
                        today = date.fromisoformat(today)
                days = int(days)
                if days < 0:
                        raise ValueError("negative days")
                return sorted(
                        name for name, expiry in self.items.items()
                        if 0 <= (expiry - today).days <= days
                )

        def soonest_expiry(self):
                "أقرب تاريخ انتهاء (الاسم, التاريخ)."
                if not self.items:
                        return None
                name = min(self.items, key=lambda key: self.items[key])
                return name, self.items[name]


__all__ = ["ExpiryTracker"]
