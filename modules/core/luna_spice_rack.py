"""luna_spice_rack — رف التوابل.

إدارة مخزون التوابل واقتراح البدائل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SUBSTITUTES = {
    "cumin": ["caraway", "chili"],
    "paprika": ["cayenne", "chili"],
    "cinnamon": ["nutmeg", "allspice"],
    "oregano": ["thyme", "marjoram"],
}


def is_available(rack, spice):
        "هل التوابل متوفرة؟"
        if not isinstance(rack, dict):
                raise ValueError("rack must be dict")
        return rack.get(spice, 0) > 0


def low_stock(rack, threshold=0.5):
        "التوابل قاربت على النفاد."
        threshold = float(threshold)
        if threshold < 0:
                raise ValueError("negative threshold")
        return sorted(s for s, amount in rack.items() if amount < threshold)


def substitute_for(spice):
        "اقتراح بديل."
        if spice not in SUBSTITUTES:
                return []
        return list(SUBSTITUTES[spice])


def blend_count(rack):
        "عدد أنواع التوابل المتوفرة."
        if not isinstance(rack, dict):
                raise ValueError("rack must be dict")
        return sum(1 for amount in rack.values() if amount > 0)


def refill_plan(rack, target=1.0):
        "خطة إعادة التعبئة."
        target = float(target)
        if target < 0:
                raise ValueError("negative target")
        plan = {}
        for spice, amount in rack.items():
                need = round(max(target - float(amount), 0.0), 2)
                if need > 0:
                        plan[spice] = need
        return plan


__all__ = [
    "SUBSTITUTES", "is_available", "low_stock",
    "substitute_for", "blend_count", "refill_plan",
]
